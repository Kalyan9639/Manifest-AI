from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List

class PunchInEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        filters = []
        punch_ins = manifest_data.get('punch_ins', [])
        
        if not punch_ins:
            return []
            
        # Use a stable, instant static punch-in for the entire clip
        # as per senior editing practices. This avoids zoompan instability.
        scale = punch_ins[0].get('scale', 1.2)
        
        # Crop the center of the frame by the scale factor
        filters.append(f"crop=iw/{scale}:ih/{scale}")
            
        return filters
