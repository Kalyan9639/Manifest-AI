import re
import json
from manifestcut.manifest.schema import (
    ReelManifest, ClipManifest, PunchInEffect, CaptionAnchor, SFXEvent
)
from manifestcut.config import PlatformPreset

def parse_markdown_to_manifest(markdown_str: str, source_video: str, preset: PlatformPreset) -> ReelManifest:
    """Parses LLM markdown into a validated ReelManifest."""
    clips = []
    
    # Split into sections by "## Clip"
    sections = re.split(r'(?i)##\s*clip', markdown_str)
    
    for i, section in enumerate(sections[1:], 1):
        clip = ClipManifest(
            clip_id=i,
            title=f"Clip {i}",
            start_seconds=0.0,
            end_seconds=0.0,
            description=""
        )
        
        # Extract title/description
        lines = section.strip().split('\n')
        if lines:
            # First line often contains the clip description "1: The Hook"
            clip.description = lines[0].strip(' :*-')
            
        # Regex matching for fields
        start_match = re.search(r'\*\*Start:\*\*\s*([\d.]+)', section, re.IGNORECASE)
        end_match = re.search(r'\*\*End:\*\*\s*([\d.]+)', section, re.IGNORECASE)
        
        if start_match:
            clip.start_seconds = float(start_match.group(1))
        if end_match:
            clip.end_seconds = float(end_match.group(1))
            
        punch_match = re.search(r'\*\*Punch-in:\*\*\s*at\s*([\d.]+),\s*scale\s*([\d.]+),\s*duration\s*([\d.]+)', section, re.IGNORECASE)
        if punch_match:
            clip.punch_ins.append(PunchInEffect(
                timestamp=float(punch_match.group(1)),
                scale=float(punch_match.group(2)),
                duration=float(punch_match.group(3))
            ))
            
        caption_match = re.search(r'\*\*Caption anchor:\*\*\s*"([^"]+)"', section, re.IGNORECASE)
        if caption_match:
            clip.captions.append(CaptionAnchor(
                text=caption_match.group(1),
                start=clip.start_seconds,
                end=clip.start_seconds + 3.0,
                style=preset.caption_style
            ))
            
        sfx_match = re.search(r'\*\*SFX:\*\*\s*([a-zA-Z_]+)\s*at\s*([\d.]+)', section, re.IGNORECASE)
        if sfx_match:
            clip.sfx_events.append(SFXEvent(
                sfx_name=sfx_match.group(1).strip(),
                timestamp=float(sfx_match.group(2))
            ))
            
        # Default volume levels from preset
        clip.bgm_volume_speech = preset.bgm_volume_speech
        clip.bgm_volume_gap = preset.bgm_volume_gap
        
        clips.append(clip)

    manifest = ReelManifest(
        source_video=source_video,
        platform=preset.name,
        resolution=preset.resolution,
        clips=clips,
        encoding=preset.encoding.model_dump()
    )
    
    return manifest
