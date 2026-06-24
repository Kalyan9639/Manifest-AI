from typing import List, Dict, Any
from manifestcut.manifest.schema import ReelManifest

def align_manifest_to_words(manifest: ReelManifest, words: List[Dict[str, Any]]) -> ReelManifest:
    """
    Adjusts the start and end timestamps of each clip in the manifest to align 
    with the nearest actual word boundaries from the transcription.
    """
    if not words:
        return manifest
        
    for clip in manifest.clips:
        old_start = clip.start_seconds
        old_end = clip.end_seconds
        
        # Find the word starting closest to old_start
        closest_start_word = min(words, key=lambda w: abs(w['start'] - old_start))
        
        # Find the word ending closest to old_end
        closest_end_word = min(words, key=lambda w: abs(w['end'] - old_end))
        
        # Snap start and end to boundaries
        new_start = closest_start_word['start']
        new_end = closest_end_word['end']
        
        # Apply a natural safety padding (e.g. 0.1s before start, 0.1s after end)
        # to ensure trailing/leading audio phonemes aren't clipped
        new_start = max(0.0, new_start - 0.1)
        new_end = new_end + 0.1
        
        # Ensure we maintain a valid clip duration (at least 0.5 seconds)
        if new_end > new_start + 0.5:
            # Round to 2 decimal places for clean manifest representation
            clip.start_seconds = round(new_start, 2)
            clip.end_seconds = round(new_end, 2)
            
            # Since the clip start/end shifted, adjust the absolute timestamps 
            # of captions, punch-ins, and SFX to match the new boundaries.
            for caption in clip.captions:
                # If caption was aligned to start, keep it aligned to start
                if abs(caption.start - old_start) < 0.05:
                    duration = caption.end - caption.start
                    caption.start = clip.start_seconds
                    caption.end = round(clip.start_seconds + duration, 2)
                else:
                    # Otherwise clamp it within the new boundaries
                    caption.start = max(clip.start_seconds, min(caption.start, clip.end_seconds))
                    caption.end = max(clip.start_seconds, min(caption.end, clip.end_seconds))
            
            for punch in clip.punch_ins:
                punch.timestamp = max(clip.start_seconds, min(punch.timestamp, clip.end_seconds))
                
            for sfx in clip.sfx_events:
                sfx.timestamp = max(clip.start_seconds, min(sfx.timestamp, clip.end_seconds))
                
    # Enforce maximum duration constraint post-alignment
    from manifestcut.config import load_platform_preset
    try:
        preset = load_platform_preset(manifest.platform)
        max_dur = preset.max_duration_seconds
    except Exception:
        max_dur = 90.0

    total_dur = 0.0
    pruned_clips = []
    
    for clip in manifest.clips:
        clip_dur = clip.end_seconds - clip.start_seconds
        if clip_dur <= 0:
            continue
            
        trans_dur = manifest.transition_duration if clip.transition != "none" else 0.0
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
            
    manifest.clips = pruned_clips
    return manifest
