import click
from dotenv import load_dotenv
import PIL.Image

# Monkey-patch Pillow 10+ for MoviePy 1.0.3 compatibility
if not hasattr(PIL.Image, 'ANTIALIAS'):
    PIL.Image.ANTIALIAS = PIL.Image.Resampling.LANCZOS
if not hasattr(PIL.Image, 'CUBIC'):
    PIL.Image.CUBIC = PIL.Image.Resampling.BICUBIC

from manifestcut.pipeline import run_pipeline

load_dotenv()

@click.group()
def cli():
    """ManifestCut AI - High-Fidelity AI-Driven Short-Form Content Engine."""
    pass

@cli.command()
@click.argument('video_path', type=click.Path(exists=True))
@click.option('--platform', default='tiktok', type=click.Choice(['tiktok', 'reels', 'shorts', 'linkedin', 'x'], case_sensitive=False))
@click.option('--bgm', default=None, type=click.Path(exists=True), help="Path to background music file")
@click.option('--output', default='output_reel.mp4', help="Output file path")
@click.option('--no-review', is_flag=True, help="Skip human review and render automatically")
@click.option('--ollama-model', default='gemma3:12b-cloud', help="Ollama model to use for planning")
@click.option('--caption-style', type=click.Choice(['word_pop', 'subtitle']), help="Override preset caption style")
@click.option('--prompt', default=None, help="Custom instructions for editing the video")
@click.option('--manifest', default=None, type=click.Path(exists=True), help="Bypass AI and use an existing JSON manifest")
def create(video_path, platform, bgm, output, no_review, caption_style, ollama_model, prompt, manifest):
    """Generates a viral reel from a long-form video."""
    click.echo(click.style(f"Starting ManifestCut Pipeline for {platform.upper()}", fg='cyan', bold=True))
    run_pipeline(video_path, platform, bgm, output, skip_review=no_review, caption_style=caption_style, ollama_model=ollama_model, prompt=prompt, manifest_file=manifest)

if __name__ == '__main__':
    cli()
