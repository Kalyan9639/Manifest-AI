from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List
import os
from PIL import Image, ImageDraw, ImageFont

class CaptionsEdit(BaseEdit):
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        # Captions are overlaid using MoviePy or a pre-generated subtitle file.
        # If using FFmpeg we can use the `subtitles` filter or overlay transparent images.
        return []

    def generate_caption_images(self, words: List[Dict[str, Any]], output_dir: str, resolution: tuple[int, int], style: str = "word_pop"):
        """Generates transparent PNGs for each word/phrase."""
        os.makedirs(output_dir, exist_ok=True)
        width, height = resolution
        
        # We need a robust fallback for fonts
        assets_font_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "..", "assets", "fonts")
        font_paths = [
            os.path.join(assets_font_dir, "Poppins-Bold.ttf"),
            os.path.join(assets_font_dir, "OpenSans-Bold.ttf"),
            os.path.join(assets_font_dir, "custom_font.ttf"),
            "C:/Windows/Fonts/arialbd.ttf", 
            "C:/Windows/Fonts/segoeuib.ttf"
        ]
        font_path = None
        for fp in font_paths:
            if os.path.exists(fp):
                font_path = fp
                break
                
        if not font_path:
            raise RuntimeError("No suitable bold font found for captions.")
            
        font = ImageFont.truetype(font_path, int(height * 0.04))
        
        # Simple word pop implementation
        images = []
        for i, word_data in enumerate(words):
            img = Image.new("RGBA", resolution, (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            text = word_data['word'].strip()
            
            position = (width // 2, int(height * 0.75)) # Lower third
            
            # Text bounding box
            bbox = draw.textbbox(position, text, font=font, anchor="mm")
            padding = 15
            rect = (bbox[0]-padding, bbox[1]-padding, bbox[2]+padding, bbox[3]+padding)
            
            # Draw background
            draw.rounded_rectangle(rect, radius=10, fill=(0, 0, 0, 180))
            # Draw text
            color = "yellow" if style == "word_pop" else "white"
            draw.text(position, text, font=font, fill=color, anchor="mm", stroke_width=3, stroke_fill="black")
            
            img_path = os.path.join(output_dir, f"caption_{i:04d}.png")
            img.save(img_path)
            images.append({
                "path": img_path,
                "start": word_data['start'],
                "end": word_data['end']
            })
            
        return images
