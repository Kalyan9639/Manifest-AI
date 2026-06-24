import subprocess
import json
from pathlib import Path
import imageio_ffmpeg
from moviepy.editor import VideoFileClip

def get_ffmpeg_binary() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()

def extract_audio(video_path: str, output_path: str, sample_rate: int = 16000, channels: int = 1):
    """Extracts audio from video to WAV."""
    cmd = [
        get_ffmpeg_binary(), '-i', video_path, '-vn', 
        '-acodec', 'pcm_s16le', '-ar', str(sample_rate), '-ac', str(channels), 
        '-y', output_path
    ]
    subprocess.run(cmd, check=True, capture_output=True)

def get_video_info(video_path: str) -> dict:
    """Uses MoviePy to get video duration, resolution, and fps (bypasses ffprobe)."""
    with VideoFileClip(video_path) as clip:
        return {
            "width": clip.w,
            "height": clip.h,
            "fps": clip.fps,
            "duration": clip.duration
        }

def get_audio_duration(audio_path: str) -> float:
    """Uses MoviePy to get audio duration safely without parsing video metadata."""
    from moviepy.editor import AudioFileClip
    with AudioFileClip(audio_path) as clip:
        return clip.duration

def run_ffmpeg_filtergraph(input_path: str, filter_complex: str, output_path: str, encoding_opts: dict):
    """Executes a complex filter graph in a single pass."""
    cmd = [get_ffmpeg_binary(), '-i', input_path, '-filter_complex', filter_complex]
    
    # Add encoding options
    cmd.extend(['-c:v', encoding_opts.get('codec', 'libx264')])
    cmd.extend(['-crf', str(encoding_opts.get('crf', 18))])
    cmd.extend(['-preset', encoding_opts.get('preset', 'slow')])
    cmd.extend(['-c:a', encoding_opts.get('audio_codec', 'aac')])
    cmd.extend(['-b:a', encoding_opts.get('audio_bitrate', '192k')])
    cmd.extend(['-movflags', '+faststart'])
    cmd.extend(['-y', output_path])
    
    subprocess.run(cmd, check=True, capture_output=True)
