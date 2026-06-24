import os
import subprocess
from pathlib import Path
from typing import Dict, Any, List
from manifestcut.manifest.schema import ReelManifest
from manifestcut.engine.ffmpeg_utils import get_ffmpeg_binary
from manifestcut.engine.edits.aspect_ratio import AspectRatioEdit
from manifestcut.engine.edits.color_correction import ColorCorrectionEdit
from manifestcut.engine.edits.punch_in import PunchInEdit
from manifestcut.engine.edits.captions import CaptionsEdit
from manifestcut.engine.edits.sfx import SFXEdit
from manifestcut.engine.edits.transitions import TransitionEdit
from moviepy.editor import VideoFileClip, AudioFileClip, CompositeVideoClip, CompositeAudioClip, ImageClip

def render_reel(manifest: ReelManifest, temp_dir: str, output_path: str, words: List[Dict[str, Any]] = None):
    """Renders the final reel using a premium 4-stage pipeline."""
    os.makedirs(temp_dir, exist_ok=True)
    
    source_video = manifest.source_video
    aspect_edit = AspectRatioEdit(manifest.aspect_ratio if hasattr(manifest, 'aspect_ratio') else "9:16")
    cc_edit = ColorCorrectionEdit()
    punch_in_edit = PunchInEdit()
    trans_edit = TransitionEdit()
    sfx_edit = SFXEdit()
    cap_edit = CaptionsEdit()
    
    # ---------------------------------------------------------
    # STAGE 1: Per-Clip Extraction & Filtering via FFmpeg
    # ---------------------------------------------------------
    processed_clip_paths = []
    clip_durations = []
    transitions = ["none"]
    
    for i, clip_manifest in enumerate(manifest.clips):
        punch_filters = punch_in_edit.get_ffmpeg_filters(clip_manifest.model_dump(), resolution=manifest.resolution)
        
        filter_chain = []
        input_label = "[0:v]"
        
        if punch_filters:
            filter_chain.append(f"{input_label}{punch_filters[0]}[punch_out]")
            input_label = "[punch_out]"
            
        ar_filters = aspect_edit.get_ffmpeg_filters(clip_manifest.model_dump(), input_label=input_label)
        filter_chain.extend(ar_filters)
        
        cc_filters = cc_edit.get_ffmpeg_filters(manifest.model_dump())
        if cc_filters:
            filter_chain.append(f"[aspect_ratio_out]{cc_filters[0]}[final_v]")
        else:
            filter_chain.append(f"[aspect_ratio_out]copy[final_v]")
            
        filter_str = ";".join(filter_chain)
        
        temp_clip_path = os.path.join(temp_dir, f"clip_{i}.mp4")
        duration = clip_manifest.end_seconds - clip_manifest.start_seconds
        
        cmd = [
            get_ffmpeg_binary(), '-y', 
            '-ss', str(clip_manifest.start_seconds), 
            '-i', source_video,
            '-t', str(duration), 
            '-filter_complex', filter_str,
            '-map', '[final_v]',
            '-map', '0:a?',
            '-c:v', manifest.encoding.get('codec', 'libx264'), 
            '-crf', str(manifest.encoding.get('crf', 18)),
            '-preset', manifest.encoding.get('preset', 'slow'),
            '-c:a', 'aac', '-b:a', '192k',
            temp_clip_path
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(f"FFmpeg extraction failed for clip {i}: {res.stderr}")
            raise RuntimeError(f"FFmpeg filter error: {res.stderr}")
            
        processed_clip_paths.append(temp_clip_path)
        clip_durations.append(duration)
        if i > 0:
            transitions.append(clip_manifest.transition)

    # ---------------------------------------------------------
    # STAGE 2: xfade Transition Assembly via FFmpeg
    # ---------------------------------------------------------
    assembled_video_path = os.path.join(temp_dir, "assembled.mp4")
    
    if len(processed_clip_paths) > 1:
        xfade_graph = trans_edit.build_xfade_filtergraph(
            num_clips=len(processed_clip_paths), 
            clip_durations=clip_durations, 
            transitions=transitions,
            default_duration=manifest.transition_duration if hasattr(manifest, 'transition_duration') else 0.3
        )
        
        cmd = [get_ffmpeg_binary(), '-y']
        for path in processed_clip_paths:
            cmd.extend(['-i', path])
            
        cmd.extend([
            '-filter_complex', xfade_graph,
            '-map', f'[v{len(processed_clip_paths)-1}]',
            '-map', f'[a{len(processed_clip_paths)-1}]',
            '-c:v', manifest.encoding.get('codec', 'libx264'),
            '-crf', str(manifest.encoding.get('crf', 18)),
            '-preset', manifest.encoding.get('preset', 'slow'),
            '-c:a', 'aac', '-b:a', '192k',
            assembled_video_path
        ])
        
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(f"FFmpeg assembly failed: {res.stderr}")
            raise RuntimeError(f"FFmpeg xfade error: {res.stderr}")
    else:
        import shutil
        shutil.copy(processed_clip_paths[0], assembled_video_path)

    # ---------------------------------------------------------
    # STAGE 3: Overlay Layer (MoviePy) for Captions, SFX, BGM
    # ---------------------------------------------------------
    base_video = VideoFileClip(assembled_video_path)
    
    flat_sfx_events = []
    mapped_words = []
    current_offset = 0.0
    
    for i, clip in enumerate(manifest.clips):
        trans_dur = 0.05 if clip.transition == "none" else (manifest.transition_duration if hasattr(manifest, 'transition_duration') else 0.3)
        if i == 0:
            trans_dur = 0
            
        clip_timeline_start = current_offset
        
        # Auto-inject transition SFX
        if clip.transition in ["slideright", "slideleft", "wipeleft"]:
            flat_sfx_events.append({
                "sfx_name": "swish" if clip.transition in ["slideleft", "slideright"] else "whoosh",
                "timestamp": clip_timeline_start
            })
            
        # Map SFX timestamp from original video to new timeline
        for sfx in clip.sfx_events:
            relative_time = max(0, sfx.timestamp - clip.start_seconds)
            flat_sfx_events.append({
                "sfx_name": sfx.sfx_name,
                "timestamp": clip_timeline_start + relative_time
            })
            
        # Map words or fallback to manifest captions
        if words:
            for w in words:
                if w['start'] >= clip.start_seconds - 0.1 and w['end'] <= clip.end_seconds + 0.1:
                    rel_start = max(0, w['start'] - clip.start_seconds)
                    rel_end = max(0, w['end'] - clip.start_seconds)
                    mapped_words.append({
                        "word": w['word'],
                        "start": clip_timeline_start + rel_start,
                        "end": clip_timeline_start + rel_end
                    })
        elif clip.captions:
            # Fallback for when --manifest is used and transcription is skipped
            for cap in clip.captions:
                mapped_words.append({
                    "word": cap.text,
                    "start": clip_timeline_start + max(0, cap.timestamp),
                    "end": clip_timeline_start + max(0, cap.timestamp) + cap.duration
                })
            
        actual_clip_dur = clip.end_seconds - clip.start_seconds
        current_offset += actual_clip_dur - trans_dur
        
    assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets")
    
    # Apply Captions
    # Adjust word timings to prevent overlaps (writing on top of each other) and gaps (flickering)
    adjusted_words = []
    for idx in range(len(mapped_words)):
        w = mapped_words[idx].copy()
        w_start = w['start']
        w_end = w['end']
        
        if idx < len(mapped_words) - 1:
            next_start = mapped_words[idx + 1]['start']
            if w_end > next_start:
                w_end = next_start
            elif next_start - w_end < 0.3:
                w_end = next_start
                
        if w_end > w_start:
            w['end'] = w_end
            adjusted_words.append(w)
            
    mapped_words = adjusted_words

    overlay_clips = []
    if mapped_words:
        cap_dir = os.path.join(temp_dir, "captions")
        cap_images = cap_edit.generate_caption_images(mapped_words, cap_dir, manifest.resolution, style="word_pop")
        for caption in cap_images:
            img_clip = ImageClip(caption['path']).set_start(caption['start']).set_duration(caption['end'] - caption['start'])
            overlay_clips.append(img_clip)
            
    if overlay_clips:
        final_video = CompositeVideoClip([base_video] + overlay_clips)
    else:
        final_video = base_video
        
    # Apply SFX and BGM
    sfx_clips = sfx_edit.get_sfx_clips(flat_sfx_events, assets_dir)
    audio_layers = []
    if final_video.audio:
        audio_layers.append(final_video.audio)
    
    audio_layers.extend(sfx_clips)
    
    if manifest.bgm_path and os.path.exists(manifest.bgm_path):
        bgm = AudioFileClip(manifest.bgm_path).set_duration(final_video.duration).volumex(manifest.clips[0].bgm_volume_gap if manifest.clips else 0.15)
        audio_layers.append(bgm)
        
    if audio_layers:
        final_audio = CompositeAudioClip(audio_layers)
        final_video = final_video.set_audio(final_audio)
        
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
    
    base_video.close()
    final_video.close()
    for clip in overlay_clips:
        clip.close()
    for clip in sfx_clips:
        clip.close()
    
    # ---------------------------------------------------------
    # STAGE 4: Final Pass: Loudnorm
    # ---------------------------------------------------------
    print("Running two-pass loudnorm normalization...")
    
    pass1_cmd = [
        get_ffmpeg_binary(), '-i', pre_norm_path, '-af', 
        'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', 
        '-f', 'null', '-'
    ]
    res = subprocess.run(pass1_cmd, capture_output=True, text=True)
    import re, json
    match = re.search(r'\{.*\}', res.stderr, re.DOTALL)
    if not match:
        print("Loudnorm pass 1 failed. Outputting without normalization.")
        import shutil
        shutil.copy(pre_norm_path, output_path)
        return
        
    try:
        ln_data = json.loads(match.group(0))
        m_i, m_tp, m_lra, m_th, offset = ln_data['input_i'], ln_data['input_tp'], ln_data['input_lra'], ln_data['input_thresh'], ln_data['target_offset']
        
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
