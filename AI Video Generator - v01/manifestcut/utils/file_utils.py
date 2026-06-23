import os
import shutil
from pathlib import Path

class TempFileManager:
    """Context manager for temporary files that cleans up on exit."""
    def __init__(self, temp_dir: str = "temp"):
        self.temp_dir = Path(temp_dir)
        self.files = []
        self.dirs = []

    def __enter__(self):
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        return self

    def register_file(self, path: str | Path):
        self.files.append(Path(path))

    def register_dir(self, path: str | Path):
        self.dirs.append(Path(path))

    def __exit__(self, exc_type, exc_val, exc_tb):
        for f in self.files:
            if f.exists() and f.is_file():
                try:
                    f.unlink()
                except Exception as e:
                    print(f"Warning: Failed to delete temp file {f}: {e}")
                    
        for d in self.dirs:
            if d.exists() and d.is_dir():
                try:
                    shutil.rmtree(d)
                except Exception as e:
                    print(f"Warning: Failed to delete temp dir {d}: {e}")

def ensure_dir(path: str | Path):
    Path(path).mkdir(parents=True, exist_ok=True)

def safe_remove(path: str | Path):
    p = Path(path)
    if p.exists() and p.is_file():
        try:
            p.unlink()
        except OSError:
            pass
