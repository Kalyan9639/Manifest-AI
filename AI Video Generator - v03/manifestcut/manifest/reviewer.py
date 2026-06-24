import os
import json
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from manifestcut.manifest.schema import ReelManifest

console = Console()

def review_manifest(manifest: ReelManifest, manifest_file: str = "current_manifest.json", skip_review: bool = False) -> ReelManifest:
    """Presents the manifest to the user for review via CLI."""
    
    # Save manifest to disk
    with open(manifest_file, "w", encoding="utf-8") as f:
        f.write(manifest.model_dump_json(indent=2))
        
    if skip_review:
        console.print(f"[bold green]Auto-approving manifest saved to {manifest_file}[/bold green]")
        return manifest
        
    console.print("\n[bold cyan]=== MANIFEST GENERATED ===[/bold cyan]")
    
    # Show a brief summary
    summary_text = f"Platform: {manifest.platform}\n"
    summary_text += f"Clips: {len(manifest.clips)}\n\n"
    for c in manifest.clips:
        summary_text += f"🎬 Clip {c.clip_id}: {c.start_seconds}s -> {c.end_seconds}s\n"
        if c.punch_ins:
            summary_text += f"  🔍 Punch-ins: {len(c.punch_ins)}\n"
        if c.captions:
            summary_text += f"  💬 Captions: {len(c.captions)}\n"
            
    console.print(Panel(summary_text, title="Reel Blueprint", border_style="cyan"))
    
    console.print(f"\n[bold yellow]The complete manifest has been saved to '{manifest_file}'.[/bold yellow]")
    console.print("You can open this file in an editor and modify timestamps, text, or effects.")
    
    while True:
        response = console.input("\n[bold green]Type 'approve' to proceed with rendering, or edit the file and press Enter to reload: [/bold green]").strip().lower()
        if response == 'approve':
            break
        elif response == '':
            console.print("[cyan]Reloading manifest...[/cyan]")
            try:
                with open(manifest_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                manifest = ReelManifest(**data)
                console.print("[green]Successfully reloaded![/green]")
                
                # Print new summary
                summary_text = ""
                for c in manifest.clips:
                    summary_text += f"🎬 Clip {c.clip_id}: {c.start_seconds}s -> {c.end_seconds}s\n"
                console.print(Panel(summary_text, title="Updated Blueprint", border_style="cyan"))
            except Exception as e:
                console.print(f"[bold red]Error reloading manifest: {e}[/bold red]")
                console.print("Please fix the JSON errors and try again.")
    
    return manifest
