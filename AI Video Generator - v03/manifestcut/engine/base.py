from abc import ABC, abstractmethod
from typing import Any, Dict, List

class BaseEdit(ABC):
    """Abstract base class for all video edits."""
    
    @abstractmethod
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        """Apply this edit to a MoviePy clip (or similar). Returns modified clip."""
        pass
    
    @abstractmethod  
    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        """Return FFmpeg filter strings for single-pass rendering."""
        pass
