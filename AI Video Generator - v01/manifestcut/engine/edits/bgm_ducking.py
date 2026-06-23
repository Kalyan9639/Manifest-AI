import numpy as np
import librosa
from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List

class BGMDuckingEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        return []

    def compute_volume_envelope(self, speech_audio_path: str, vol_speech: float = 0.12, vol_gap: float = 0.65) -> callable:
        """Returns a vectorized function for BGM volume ducking based on speech presence."""
        y, sr = librosa.load(speech_audio_path, sr=16000)
        
        # Calculate RMS energy
        rms = librosa.feature.rms(y=y)[0]
        threshold = np.mean(rms) * 0.5
        
        # Identify speech frames
        is_speech = rms > threshold
        
        # Smooth the speech presence array
        window_size = int(sr * 0.3 / 512) # 300ms smoothing window
        if window_size > 0:
            is_speech = np.convolve(is_speech, np.ones(window_size)/window_size, mode='same') > 0.5
            
        def volume_fn(t):
            # t can be an array of times
            if isinstance(t, (int, float)):
                t = np.array([t])
            
            frame_indices = np.clip((t * sr / 512).astype(int), 0, len(is_speech)-1)
            speech_presence = is_speech[frame_indices]
            
            # Map True to vol_speech, False to vol_gap
            volumes = np.where(speech_presence, vol_speech, vol_gap)
            return volumes
            
        return np.vectorize(volume_fn, signature='()->()')
