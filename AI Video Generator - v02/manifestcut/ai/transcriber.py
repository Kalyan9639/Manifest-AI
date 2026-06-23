import os
import json
from groq import Groq
from typing import List, Dict, Any
from manifestcut.engine.audio_extractor import extract_and_split_audio
from manifestcut.engine.ffmpeg_utils import get_video_info

class TranscriptionResult:
    def __init__(self, segments: List[Dict[str, Any]], words: List[Dict[str, Any]], duration: float):
        self.segments = segments
        self.words = words
        self.duration = duration

def transcribe_video(video_path: str, temp_dir: str = "temp_audio") -> TranscriptionResult:
    """Extracts audio, chunks it, and transcribes using Groq Whisper-large-v3-turbo."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY environment variable not set")
        
    client = Groq(api_key=api_key)
    video_info = get_video_info(video_path)
    video_duration = video_info["duration"]
    
    chunk_paths = extract_and_split_audio(video_path, temp_dir, chunk_duration=780)
    
    all_segments = []
    all_words = []
    time_offset = 0.0
    
    for i, chunk in enumerate(chunk_paths):
        with open(chunk, 'rb') as audio_file:
            # We use whisper-large-v3-turbo which is 216x real-time
            transcription = client.audio.transcriptions.create(
                file=(chunk, audio_file.read()),
                model="whisper-large-v3-turbo",
                response_format="verbose_json",
                language="en",
                timestamp_granularities=["word", "segment"]
            )
        
        # Parse the output
        data = json.loads(transcription.model_dump_json())
        
        chunk_segments = data.get('segments', [])
        chunk_words = data.get('words', [])
        
        if chunk_segments:
            # Add offset to timestamps
            for seg in chunk_segments:
                seg['start'] += time_offset
                seg['end'] += time_offset
                all_segments.append(seg)
                
        if chunk_words:
            for word in chunk_words:
                word['start'] += time_offset
                word['end'] += time_offset
                all_words.append(word)
                
        # Always update time_offset based on the chunk duration to maintain sync
        from manifestcut.engine.ffmpeg_utils import get_audio_duration
        time_offset += get_audio_duration(chunk)
            
    return TranscriptionResult(segments=all_segments, words=all_words, duration=time_offset or video_duration)
