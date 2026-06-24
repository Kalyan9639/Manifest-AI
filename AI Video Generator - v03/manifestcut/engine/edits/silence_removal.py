import librosa
from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List

class SilenceRemovalEdit(BaseEdit):
    def __init__(self, threshold_db: int = -35, min_duration_ms: int = 300):
        self.threshold_db = threshold_db
        self.min_duration_ms = min_duration_ms
        
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        # This is handled during clip trimming, not as a video filter
        return []

    def compute_keep_segments(self, audio_path: str) -> List[tuple[float, float]]:
        y, sr = librosa.load(audio_path, sr=16000)
        intervals = librosa.effects.split(y, top_db=abs(self.threshold_db))
        
        keep_segments = []
        for start_idx, end_idx in intervals:
            start_time = start_idx / sr
            end_time = end_idx / sr
            if (end_time - start_time) * 1000 >= self.min_duration_ms:
                keep_segments.append((max(0, start_time - 0.05), end_time + 0.05))
        return keep_segments
