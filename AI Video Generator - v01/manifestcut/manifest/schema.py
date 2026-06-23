from pydantic import BaseModel, Field
from typing import List, Optional, Tuple, Dict, Any

class PunchInEffect(BaseModel):
    timestamp: float           # When to start the zoom
    scale: float = 1.2         # Zoom factor (1.0 = no zoom)
    duration: float = 2.0      # How long to hold the zoom

class CaptionAnchor(BaseModel):
    text: str                  # The caption text
    start: float               # Start timestamp
    end: float                 # End timestamp
    style: str = "word_pop"    # "word_pop" or "subtitle"

class SFXEvent(BaseModel):
    sfx_name: str              # e.g., "whoosh", "pop", "ding"
    timestamp: float           # When to play it

class SpeedRamp(BaseModel):
    start: float
    end: float
    speed_factor: float        # 0.5 = half speed, 2.0 = double

class ClipManifest(BaseModel):
    clip_id: int
    title: str
    start_seconds: float
    end_seconds: float
    description: str
    punch_ins: List[PunchInEffect] = Field(default_factory=list)
    captions: List[CaptionAnchor] = Field(default_factory=list)
    sfx_events: List[SFXEvent] = Field(default_factory=list)
    speed_ramps: List[SpeedRamp] = Field(default_factory=list)
    bgm_volume_speech: float = 0.12
    bgm_volume_gap: float = 0.65
    transition_in: str = "none"
    transition_out: str = "crossfade"

class ReelManifest(BaseModel):
    """The complete blueprint for a single reel."""
    version: str = "1.0"
    source_video: str
    platform: str
    resolution: Tuple[int, int]
    clips: List[ClipManifest]
    bgm_path: Optional[str] = None
    global_color_correction: Optional[Dict[str, float]] = None
    encoding: Dict[str, Any] = Field(default_factory=dict)
