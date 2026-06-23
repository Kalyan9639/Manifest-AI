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
            
        resolution = kwargs.get('resolution', (1080, 1920))
        w, h = resolution
        
        # Build complex zoompan expressions
        # We need to chain them or handle them frame by frame
        # For simplicity, if there's one punch-in:
        for p in punch_ins:
            start = p.get('timestamp', 0)
            duration = p.get('duration', 2.0)
            end = start + duration
            scale = p.get('scale', 1.2)
            
            # zoompan=z='if(between(in_time,T1,T2),1.2,1)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'
            z_expr = f"if(between(in_time,{start},{end}),{scale},1)"
            x_expr = "iw/2-(iw/zoom/2)"
            y_expr = "ih/2-(ih/zoom/2)"
            filters.append(f"zoompan=z='{z_expr}':d=1:x='{x_expr}':y='{y_expr}':s={w}x{h}[punch_out]")
            
        return filters
