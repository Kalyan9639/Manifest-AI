from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List
import librosa
import numpy as np

class RhythmicCutEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        return []

    def get_beat_times(self, audio_path: str) -> np.ndarray:
        y, sr = librosa.load(audio_path, sr=16000)
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
        beat_times = librosa.frames_to_time(beats, sr=sr)
        return beat_times
