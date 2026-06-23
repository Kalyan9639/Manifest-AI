import os
import subprocess
from pathlib import Path
from manifestcut.engine.ffmpeg_utils import extract_audio, get_ffmpeg_binary

def extract_and_split_audio(video_path: str, output_dir: str, chunk_duration: int = 780) -> list[str]:
    """Extracts audio and splits it into chunks to avoid Groq 25MB limits."""
    os.makedirs(output_dir, exist_ok=True)
    full_audio_path = os.path.join(output_dir, "full_audio.wav")
    
    # Extract mono 16kHz WAV
    extract_audio(video_path, full_audio_path)
    
    # Split audio
    chunk_pattern = os.path.join(output_dir, "chunk_%03d.wav")
    cmd = [
        get_ffmpeg_binary(), '-i', full_audio_path, '-f', 'segment', 
        '-segment_time', str(chunk_duration), '-c', 'copy', chunk_pattern
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    
    # List and return chunks
    chunks = [str(Path(output_dir) / f) for f in sorted(os.listdir(output_dir)) if f.startswith("chunk_") and f.endswith(".wav")]
    return chunks
