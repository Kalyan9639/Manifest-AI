from manifestcut.engine.base import BaseEdit
from typing import Dict, Any, List

class AspectRatioEdit(BaseEdit):
    def __init__(self, target_ratio: str = "9:16"):
        self.target_ratio = target_ratio
        
    def apply(self, clip: Any, manifest_data: Dict[str, Any], **kwargs) -> Any:
        # In MoviePy, we would do a crop and blur overlay.
        # But for full rendering we prefer FFmpeg.
        return clip

    def get_ffmpeg_filters(self, manifest_data: Dict[str, Any], **kwargs) -> List[str]:
        input_label = kwargs.get('input_label', '[0:v]')
        if self.target_ratio == "9:16":
            # Blurred pillarbox: split, scale+blur for bg, scale for fg, overlay
            return [
                f"{input_label}split[original][blurred]",
                "[blurred]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=20[bg]",
                "[original]scale=1080:1920:force_original_aspect_ratio=decrease[fg]",
                "[bg][fg]overlay=(W-w)/2:(H-h)/2[aspect_ratio_out]"
            ]
        elif self.target_ratio == "4:5":
            return [
                f"{input_label}split[original][blurred]",
                "[blurred]scale=1080:1350:force_original_aspect_ratio=increase,crop=1080:1350,gblur=sigma=20[bg]",
                "[original]scale=1080:1350:force_original_aspect_ratio=decrease[fg]",
                "[bg][fg]overlay=(W-w)/2:(H-h)/2[aspect_ratio_out]"
            ]
        elif self.target_ratio == "16:9":
            # For 16:9, just scale to 1920x1080
            return [f"{input_label}scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black[aspect_ratio_out]"]
        return [f"{input_label}copy[aspect_ratio_out]"]
