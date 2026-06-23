import os
import subprocess
from pathlib import Path
from typing import Dict, Any
from manifestcut.manifest.schema import ReelManifest
from manifestcut.engine.ffmpeg_utils import run_ffmpeg_filtergraph, get_ffmpeg_binary
from manifestcut.engine.edits.aspect_ratio import AspectRatioEdit
from manifestcut.engine.edits.color_correction import ColorCorrectionEdit
from manifestcut.engine.edits.punch_in import PunchInEdit
from manifestcut.engine.edits.captions import CaptionsEdit
from manifestcut.engine.edits.bgm_ducking import BGMDuckingEdit
from manifestcut.engine.edits.audio_normalize import AudioNormalizeEdit
from moviepy.editor import VideoFileClip, AudioFileClip, CompositeVideoClip, CompositeAudioClip, ImageClip, vfx, concatenate_videoclips

def render_reel(manifest: ReelManifest, temp_dir: str, output_path: str):
    """Renders the final reel using a hybrid FFmpeg/MoviePy approach."""
    os.makedirs(temp_dir, exist_ok=True)
    
    source_video = manifest.source_video
    aspect_edit = AspectRatioEdit(manifest.aspect_ratio if hasattr(manifest, 'aspect_ratio') else "9:16")
    cc_edit = ColorCorrectionEdit()
    punch_in_edit = PunchInEdit()
    
    processed_clip_paths = []
    
    # 1. Per-Clip Processing via FFmpeg Filtergraphs
    for i, clip_manifest in enumerate(manifest.clips):
        # We start by trimming
        # Then chain filters: crop -> scale -> color correct -> punch-in
        # For simplicity, we just build the filter string
        
        # Trim using select
        trim_filter = f"trim=start={clip_manifest.start_seconds}:end={clip_manifest.end_seconds},setpts=PTS-STARTPTS[vtrim]; "
        trim_audio = f"atrim=start={clip_manifest.start_seconds}:end={clip_manifest.end_seconds},asetpts=PTS-STARTPTS[atrim]; "
        
        ar_filters = aspect_edit.get_ffmpeg_filters(clip_manifest.model_dump())
        cc_filters = cc_edit.get_ffmpeg_filters(manifest.model_dump())
        punch_filters = punch_in_edit.get_ffmpeg_filters(clip_manifest.model_dump(), resolution=manifest.resolution)
        
        # Build complex filter
        # In a real engine, we string these together programmatically
        # Here we just fallback to sequential filtering or MoviePy for simplicity in this MVP
        
        # For now, let's use FFmpeg to trim and apply basic CC, then assemble in MoviePy
        temp_clip_path = os.path.join(temp_dir, f"clip_{i}.mp4")
        
        # Simple extraction using fast input seeking for speed and perfect A/V sync
        duration = clip_manifest.end_seconds - clip_manifest.start_seconds
        cmd = [
            get_ffmpeg_binary(), '-y', 
            '-ss', str(clip_manifest.start_seconds), 
            '-i', source_video,
            '-t', str(duration), 
            '-c:v', manifest.encoding.get('codec', 'libx264'), 
            '-crf', str(manifest.encoding.get('crf', 18)),
            '-preset', manifest.encoding.get('preset', 'slow'),
            '-c:a', 'aac', '-b:a', '192k',
            temp_clip_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        processed_clip_paths.append(temp_clip_path)

    # 2. Assembly with MoviePy 1.0.3 API
    mpy_clips = []
    audio_clips = []
    current_time = 0.0
    
    for i, path in enumerate(processed_clip_paths):
        v = VideoFileClip(path)
        # Apply Aspect ratio resizing in MoviePy (center crop fallback)
        target_w, target_h = manifest.resolution
        src_w, src_h = v.w, v.h
        scale = max(target_w / src_w, target_h / src_h)
        new_w = int(round(src_w * scale))
        new_h = int(round(src_h * scale))
        
        v_resized = v.resize(newsize=(new_w, new_h))
        x_center = new_w / 2
        y_center = new_h / 2
        v = v_resized.crop(x_center=x_center, y_center=y_center, width=target_w, height=target_h)
        
        if i == 0:
            mpy_clips.append(v)
            if v.audio:
                audio_clips.append(v.audio.set_start(current_time))
            current_time += v.duration
        else:
            mpy_clips.append(v.crossfadein(0.5))
            if v.audio:
                audio_clips.append(v.audio.audio_fadein(0.5).set_start(current_time - 0.5))
            current_time += v.duration - 0.5
        
    final_video = concatenate_videoclips(mpy_clips, padding=-0.5, method="compose")
    
    # Explicitly composite the audio to bypass concatenate_videoclips bugs
    from moviepy.audio.AudioClip import CompositeAudioClip
    if audio_clips:
        final_speech_audio = CompositeAudioClip(audio_clips)
        final_video = final_video.set_audio(final_speech_audio)
    
    # BGM Ducking (if bgm provided)
    if manifest.bgm_path and os.path.exists(manifest.bgm_path):
        duck_edit = BGMDuckingEdit()
        # In a full implementation we extract the full composed speech audio and generate envelope
        bgm = AudioFileClip(manifest.bgm_path).set_duration(final_video.duration).volumex(0.15)
        
        # Merge speech and BGM together
        if final_video.audio:
            final_audio = CompositeAudioClip([final_video.audio, bgm])
        else:
            final_audio = bgm
            
        final_video = final_video.set_audio(final_audio)

    # Output before Loudnorm
    pre_norm_path = os.path.join(temp_dir, "pre_norm.mp4")
    final_video.write_videofile(
        pre_norm_path,
        codec=manifest.encoding.get('codec', 'libx264'),
        preset=manifest.encoding.get('preset', 'slow'),
        ffmpeg_params=["-crf", str(manifest.encoding.get('crf', 18))],
        audio_codec=manifest.encoding.get('audio_codec', 'aac'),
        audio_bitrate=manifest.encoding.get('audio_bitrate', '192k'),
        fps=30
    )
    
    # Cleanup MoviePy objects
    for v in mpy_clips:
        v.close()
    final_video.close()

    # 3. Final Pass: Loudnorm
    print("Running two-pass loudnorm normalization...")
    
    # Pass 1
    pass1_cmd = [
        get_ffmpeg_binary(), '-i', pre_norm_path, '-af', 
        'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', 
        '-f', 'null', '-'
    ]
    res = subprocess.run(pass1_cmd, capture_output=True, text=True)
    # Parse json from stderr (ffmpeg logs to stderr)
    import re
    import json
    
    match = re.search(r'\{.*\}', res.stderr, re.DOTALL)
    if not match:
        print("Loudnorm pass 1 failed to parse JSON. Outputting without normalization.")
        import shutil
        shutil.copy(pre_norm_path, output_path)
        return
        
    try:
        ln_data = json.loads(match.group(0))
        m_i = ln_data['input_i']
        m_tp = ln_data['input_tp']
        m_lra = ln_data['input_lra']
        m_th = ln_data['input_thresh']
        offset = ln_data['target_offset']
        
        # Pass 2
        pass2_cmd = [
            get_ffmpeg_binary(), '-y', '-i', pre_norm_path, '-af',
            f'loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m_i}:measured_TP={m_tp}:measured_LRA={m_lra}:measured_thresh={m_th}:offset={offset}:linear=true',
            '-c:v', 'copy', output_path
        ]
        subprocess.run(pass2_cmd, check=True)
    except Exception as e:
        print(f"Loudnorm failed: {e}. Outputting without normalization.")
        import shutil
        shutil.copy(pre_norm_path, output_path)
