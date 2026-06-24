from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List

class JumpCutsEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        return []
    
    def compute_jump_cuts(self, words: List[Dict[str, Any]]) -> List[tuple[float, float]]:
        filler_words = {"um", "uh", "ah", "like"}
        cut_segments = []
        
        for i, word_data in enumerate(words):
            word_text = word_data['word'].strip().lower()
            if word_text in filler_words:
                cut_segments.append((word_data['start'], word_data['end']))
                
        return cut_segments
