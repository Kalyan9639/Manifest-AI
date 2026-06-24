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
            
        sfx_matches = re.finditer(r'\*\*SFX:\*\*\s*([a-zA-Z_]+)\s*at\s*([\d.]+)', section, re.IGNORECASE)
        for sfx_match in sfx_matches:
            clip.sfx_events.append(SFXEvent(
                sfx_name=sfx_match.group(1).strip(),
                timestamp=float(sfx_match.group(2))
            ))
            
        transition_match = re.search(r'\*\*Transition:\*\*\s*([a-zA-Z_]+)', section, re.IGNORECASE)
        if transition_match:
            clip.transition = transition_match.group(1).strip().lower()
        if i == 1:
            clip.transition = "none"
            
        # Default volume levels from preset
        clip.bgm_volume_speech = preset.bgm_volume_speech
        clip.bgm_volume_gap = preset.bgm_volume_gap
        
        clips.append(clip)

    # Programmatically enforce maximum duration constraint
    max_dur = preset.max_duration_seconds
    total_dur = 0.0
    pruned_clips = []
    
    for clip in clips:
        clip_dur = clip.end_seconds - clip.start_seconds
        if clip_dur <= 0:
            continue
            
        trans_dur = preset.transition_duration if clip.transition != "none" else 0.0
        if not pruned_clips:
            trans_dur = 0.0
            
        # Check if adding this clip exceeds the maximum duration
        if total_dur + clip_dur - trans_dur > max_dur:
            if not pruned_clips:
                # Truncate the first clip to fit the max duration (since we need at least one clip)
                remaining_dur = max_dur - total_dur + trans_dur
                if remaining_dur >= 1.0:
                    clip.end_seconds = round(clip.start_seconds + remaining_dur, 2)
                    # Trim captions, punch-ins, and SFX
                    clip.captions = [cap for cap in clip.captions if cap.start < clip.end_seconds]
                    for cap in clip.captions:
                        if cap.end > clip.end_seconds:
                            cap.end = clip.end_seconds
                    clip.punch_ins = [p for p in clip.punch_ins if p.timestamp < clip.end_seconds]
                    clip.sfx_events = [s for s in clip.sfx_events if s.timestamp < clip.end_seconds]
                    pruned_clips.append(clip)
            else:
                # Discard the clip entirely to avoid cutting off the last sentence mid-speech
                pass
            break
        else:
            total_dur += clip_dur - trans_dur
            pruned_clips.append(clip)
            
    clips = pruned_clips

    manifest = ReelManifest(
        source_video=source_video,
        platform=preset.name,
        aspect_ratio=preset.aspect_ratio,
        transition_duration=preset.transition_duration,
        resolution=preset.resolution,
        clips=clips,
        encoding=preset.encoding.model_dump()
    )
    
    return manifest
