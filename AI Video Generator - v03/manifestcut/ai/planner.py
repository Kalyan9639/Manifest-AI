import requests
import json
from manifestcut.config import PlatformPreset
from manifestcut.ai.prompts import get_planner_system_prompt

def generate_manifest(transcription, platform_preset: PlatformPreset, max_retries: int = 2, ollama_model: str = "gemma3:12b-cloud", custom_prompt: str = None) -> str:
    """Generates the Markdown manifest using Ollama."""
    
    import re
    transcript_text = ""
    
    # Reconstruct transcript into complete sentences using word-level boundaries
    if hasattr(transcription, 'words') and transcription.words:
        sentences = []
        current_sentence = []
        for word_info in transcription.words:
            current_sentence.append(word_info)
            # Find sentence-ending punctuation (. ! ?) 
            if re.search(r'[.!?](?:\s|$|["\'])', word_info['word']):
                start_time = current_sentence[0]['start']
                end_time = current_sentence[-1]['end']
                text = " ".join([w['word'].strip() for w in current_sentence])
                sentences.append({"start": start_time, "end": end_time, "text": text})
                current_sentence = []
                
        # Catch trailing words
        if current_sentence:
            start_time = current_sentence[0]['start']
            end_time = current_sentence[-1]['end']
            text = " ".join([w['word'].strip() for w in current_sentence])
            sentences.append({"start": start_time, "end": end_time, "text": text})
            
        for sent in sentences:
            start = f"{sent['start']:.2f}"
            end = f"{sent['end']:.2f}"
            transcript_text += f"[{start} - {end}] {sent['text']}\n"
    else:
        # Fallback to segments if words are not available
        for seg in transcription.segments:
            start = f"{seg['start']:.2f}"
            end = f"{seg['end']:.2f}"
            text = seg['text'].strip()
            transcript_text += f"[{start} - {end}] {text}\n"
    
    system_prompt = get_planner_system_prompt(platform_preset)
    
    # Append custom prompt if provided
    user_instructions = ""
    if custom_prompt:
        user_instructions = f"\n\nUSER'S CUSTOM INSTRUCTIONS:\n{custom_prompt}\nMake sure to strictly follow the above instructions when generating the manifest."
        
    user_prompt = f"""
Here is the timestamped transcript of the video:
---
{transcript_text}
---

Generate the creative blueprint (Manifest) for a {platform_preset.name} video.
CRITICAL: The total combined duration of all selected clips MUST be strictly under {platform_preset.max_duration_seconds} seconds. Do not select clips exceeding this limit under any circumstances.{user_instructions}
"""

    url = "http://localhost:11434/api/chat"
    payload = {
        "model": ollama_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "stream": False,
        "options": {
            "temperature": 0.7
        }
    }
    
    for attempt in range(max_retries):
        try:
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            result = response.json()
            return result["message"]["content"]
        except Exception as e:
            if attempt == max_retries - 1:
                raise RuntimeError(f"Failed to generate manifest from Ollama after {max_retries} attempts: {e}")
            print(f"Ollama generation failed (attempt {attempt+1}), retrying... Error: {e}")
    
    return ""
