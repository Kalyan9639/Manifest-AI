from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List

class PatternInterruptEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        return []
