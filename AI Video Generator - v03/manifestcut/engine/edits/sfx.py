from manifestcut.engine.base import BaseEdit
from manifestcut.utils.sfx_registry import resolve_sfx, get_sfx_volume
from typing import Dict, Any, List
import os

class SFXEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        return []

    def get_sfx_clips(self, sfx_events: List[Dict[str, Any]], assets_dir: str) -> List[Any]:
        """Returns a list of MoviePy AudioFileClip objects positioned at their timestamps."""
        from moviepy.editor import AudioFileClip
        sfx_clips = []
        
        for event in sfx_events:
            sfx_name = event.get('sfx_name')
            timestamp = event.get('timestamp')
            if not sfx_name or timestamp is None:
                continue
                
            sfx_path = resolve_sfx(sfx_name, assets_dir)
            if sfx_path and os.path.exists(sfx_path):
                vol = get_sfx_volume(sfx_name)
                audio_clip = AudioFileClip(sfx_path).volumex(vol).set_start(timestamp)
                sfx_clips.append(audio_clip)
                
        return sfx_clips
