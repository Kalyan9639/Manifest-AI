import re

def seconds_to_timestamp(seconds: float) -> str:
    """Converts seconds to HH:MM:SS.mmm format."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"
    return f"{m:02d}:{s:02d}.{ms:03d}"

def timestamp_to_seconds(ts: str) -> float:
    """Converts HH:MM:SS or MM:SS to seconds."""
    parts = ts.split(':')
    if len(parts) == 3:
        h, m, s = parts
        return int(h) * 3600 + int(m) * 60 + float(s)
    elif len(parts) == 2:
        m, s = parts
        return int(m) * 60 + float(s)
    else:
        return float(ts)

def clamp_time(t: float, min_t: float, max_t: float) -> float:
    """Clamps a time value between min_t and max_t."""
    return max(min_t, min(t, max_t))
