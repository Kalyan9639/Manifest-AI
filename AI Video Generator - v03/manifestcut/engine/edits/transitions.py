from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List

class TransitionEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        return []

    def build_xfade_filtergraph(self, num_clips: int, clip_durations: List[float], transitions: List[str], default_duration: float = 0.3) -> str:
        """Builds a complex FFmpeg filtergraph for applying xfade transitions across all clips."""
        if num_clips <= 1:
            return ""
            
        filters = []
        current_offset = clip_durations[0]
        
        for i in range(num_clips - 1):
            trans_type = transitions[i+1] if i+1 < len(transitions) else "fade"
            
            # xfade cannot do 0-duration, so 'none' becomes a near-instant hard cut (0.05s)
            if trans_type == "none":
                trans_type = "fade"
                current_trans_dur = 0.05
            else:
                current_trans_dur = default_duration
                
            current_offset -= current_trans_dur
            
            v_in1 = "[0:v]" if i == 0 else f"[v{i}]"
            v_in2 = f"[{i+1}:v]"
            v_out = f"[v{i+1}]"
            
            filters.append(f"{v_in1}{v_in2}xfade=transition={trans_type}:duration={current_trans_dur}:offset={current_offset}{v_out}")
            
            a_in1 = "[0:a]" if i == 0 else f"[a{i}]"
            a_in2 = f"[{i+1}:a]"
            a_out = f"[a{i+1}]"
            filters.append(f"{a_in1}{a_in2}acrossfade=d={current_trans_dur}{a_out}")
            
            current_offset += clip_durations[i+1]

        return ";".join(filters)
