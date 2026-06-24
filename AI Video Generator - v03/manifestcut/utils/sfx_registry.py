import os
from typing import Optional

# Maps abstract names to actual files in assets/sfx/
SFX_MAP = {
    # Transition SFX
    "whoosh":   "clean-whoosh.mp3",
    "swish":    "swish-swoosh-woosh-sfx.mp3",

    # Caption / Info SFX  
    "pop":      "bubble-pop.mp3",

    # Emphasis SFX
    "hit":      "cinematic-hit.mp3",
    "slam":     "cinematic-hit.mp3",
    "impact":   "huge-cinematic-reverb-impact.mp3",
    "riser":    "moodmode-riser-woosh-corporate.mp3",

    # Fallback aliases
    "ding":     "bubble-pop.mp3",  # closest available
}

# Volume multipliers based on category
SFX_VOLUME = {
    "whoosh": 0.35,
    "swish": 0.35,
    "pop": 0.15,
    "hit": 0.50,
    "slam": 0.50,
    "impact": 0.50,
    "riser": 0.50,
    "ding": 0.15,
}

def resolve_sfx(sfx_name: str, assets_dir: str) -> Optional[str]:
    """Returns absolute path to SFX, or None if not found."""
    sfx_filename = SFX_MAP.get(sfx_name.lower())
    if not sfx_filename:
        return None
        
    sfx_path = os.path.join(assets_dir, "sfx", sfx_filename)
    if os.path.exists(sfx_path):
        return sfx_path
    return None

def get_sfx_volume(sfx_name: str) -> float:
    """Returns the volume multiplier for the SFX."""
    return SFX_VOLUME.get(sfx_name.lower(), 0.30)
