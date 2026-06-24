import os
from manifestcut.config import load_platform_preset
from manifestcut.ai.transcriber import transcribe_video
from manifestcut.ai.planner import generate_manifest
from manifestcut.manifest.parser import parse_markdown_to_manifest
from manifestcut.manifest.reviewer import review_manifest
from manifestcut.engine.renderer import render_reel
from manifestcut.utils.file_utils import TempFileManager

def run_pipeline(video_path: str, platform_name: str, bgm_path: str, output_path: str, skip_review: bool = False, caption_style: str = None, ollama_model: str = "gemma3:12b-cloud", prompt: str = None, manifest_file: str = None):
    preset = load_platform_preset(platform_name)
    if caption_style:
        preset.caption_style = caption_style
    
    with TempFileManager() as temp_mgr:
        temp_dir = "temp_manifestcut"
        temp_mgr.register_dir(temp_dir)
        os.makedirs(temp_dir, exist_ok=True)
        
        if manifest_file:
            print(f"1. Loading existing JSON Manifest: {manifest_file}")
            with open(manifest_file, "r", encoding="utf-8") as f:
                import json
                data = json.load(f)
            from manifestcut.manifest.schema import ReelManifest
            manifest = ReelManifest(**data)
            
            # Ensure the bgm is applied if specified via CLI, overriding the json
            if bgm_path:
                manifest.bgm_path = bgm_path
        else:
            print("1. Transcribing video...")
            transcription = transcribe_video(video_path, temp_dir=temp_dir)
            
            print("2. Generating AI Manifest Plan...")
            markdown_plan = generate_manifest(transcription, preset, ollama_model=ollama_model, custom_prompt=prompt)
            
            print("3. Parsing Manifest...")
            manifest = parse_markdown_to_manifest(markdown_plan, video_path, preset)
            if bgm_path:
                manifest.bgm_path = bgm_path
                
            # Align clip boundaries to word boundaries if transcription is available
            if hasattr(transcription, "words") and transcription.words:
                print("3b. Aligning clip timestamps to word boundaries...")
                from manifestcut.manifest.aligner import align_manifest_to_words
                manifest = align_manifest_to_words(manifest, transcription.words)
            
        print("4. Reviewing Manifest...")
        approved_manifest = review_manifest(manifest, skip_review=skip_review)
        
        print("5. Rendering Reel...")
        words = getattr(transcription, "words", None) if 'transcription' in locals() else None
        render_reel(approved_manifest, temp_dir=temp_dir, output_path=output_path, words=words)
        
        print(f"✅ Reel created successfully: {output_path}")
