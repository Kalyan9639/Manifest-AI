import os
import json
from pathlib import Path
from pydantic import BaseModel
from typing import Tuple, Dict, Any, Optional

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
PRESETS_DIR = BASE_DIR / "presets"
ASSETS_DIR = BASE_DIR / "assets"

class EncodingConfig(BaseModel):
    codec: str = "libx264"
    crf: int = 18
    preset: str = "slow"
    audio_codec: str = "aac"
    audio_bitrate: str = "192k"

class PlatformPreset(BaseModel):
    name: str
    aspect_ratio: str
    resolution: Tuple[int, int]
    max_duration_seconds: int
    style: str
    caption_style: str
    silence_threshold_db: int
    min_silence_duration_ms: int
    punch_in_scale: float
    pattern_interrupt_interval_seconds: int
    bgm_volume_speech: float
    bgm_volume_gap: float
    transition_duration: float = 0.3
    encoding: EncodingConfig

def load_platform_preset(platform_name: str) -> PlatformPreset:
    """Loads a platform preset from JSON."""
    filepath = PRESETS_DIR / f"{platform_name.lower()}.json"
    if not filepath.exists():
        raise ValueError(f"Preset for platform '{platform_name}' not found at {filepath}")
    
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Convert resolution list to tuple for Pydantic model
    if "resolution" in data and isinstance(data["resolution"], list):
        data["resolution"] = tuple(data["resolution"])
        
    return PlatformPreset(**data)
