from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List

class AudioNormalizeEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        # This returns the two-pass loudnorm string (part 1 or 2 is handled by renderer)
        return []
