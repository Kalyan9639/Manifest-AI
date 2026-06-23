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
                
    return manifest
