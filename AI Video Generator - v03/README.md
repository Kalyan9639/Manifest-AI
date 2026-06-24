# ManifestCut AI 🎬

A High-Fidelity, AI-Driven Short-Form Content Engine designed to autonomously transform long-form videos (like podcasts, lectures, or webinars) into highly engaging, 9:16 short-form clips tailored for platforms like TikTok, Instagram Reels, YouTube Shorts, LinkedIn, and X.

---

## 📖 Table of Contents
1. [System Architecture & Methods](#system-architecture--methods)
2. [Strict Duration Constraints](#strict-duration-constraints)
3. [Prerequisites & Environment](#prerequisites--environment)
4. [Installation & Setup](#installation--setup)
5. [How to Use the CLI (Operating Modes)](#how-to-use-the-cli-operating-modes)
6. [CLI Commands & Flags Reference](#cli-commands--flags-reference)
7. [Human-in-the-Loop Review](#human-in-the-loop-review)
8. [Assets & Customization](#assets--customization)
9. [Advanced Technical Implementation](#advanced-technical-implementation)

---

## 🏗️ System Architecture & Methods

ManifestCut AI utilizes a decoupled "Plan-then-Execute" pipeline that ensures high-quality logical cuts and zero-degradation rendering. The core pipeline relies on several robust sub-methods:

### Phase I: Transcription (`manifestcut.ai.transcriber`)
Audio is extracted from the source video in highly accurate `.wav` chunks to respect API limits. These chunks are transcribed using Groq's blazingly fast `whisper-large-v3-turbo` model to get highly accurate, word-level timestamps. 
*Method Detail:* The engine implements a custom timestamp tracker (`time_offset`) that dynamically stitches the chunked JSON responses back into a seamless master transcript, safely ignoring periods of silence.

### Phase II: AI Planning (`manifestcut.ai.planner`)
A local Ollama LLM (`gemma3-12b:cloud` by default) analyzes the transcript to identify viral hooks. It factors in user-defined custom prompts and generates a creative blueprint (Manifest) in Markdown.
*Method Detail:* By executing locally, you avoid sending sensitive raw ideas over the network while minimizing LLM inference costs.

### Phase III: Parsing & Review
The AI's plan is converted into a structured JSON Manifest (`current_manifest.json`) and presented via a colorful CLI. You can manually adjust the timestamps, captions, or styling before rendering begins.

### Phase IV: Rendering & Premium Features (`manifestcut.engine.renderer`)
The rendering engine leverages a high-fidelity 4-stage pipeline combining FFmpeg filtergraphs for video assembly and MoviePy for precise audio/visual overlay layers:

1. **Stage 1: Per-Clip Extraction & Filtering (FFmpeg):** Extracts clip segments with output-seeking. Applies color correction, aspect-ratio scaling (with vertical pillarbox blur), and stable **Jump-Cut Punch-ins** (bypassing jittery `zoompan` filters in favor of precise, instant crop/scale adjustments).
2. **Stage 2: Native Transition Assembly (FFmpeg):** Chains and cross-fades clips using hardware-compatible FFmpeg `xfade` filters. Supports transition types like `fade`, `slideleft`, `slideright`, and `wipeleft` with snappy `0.3s` timing.
3. **Stage 3: Overlay & Compositing (MoviePy):** 
   - **Word-Pop Captions:** Renders transparent PNG overlays for word-by-word captions utilizing premium fonts like **Poppins-Bold** or **OpenSans-Bold**.
   - **Audio & SFX Composite:** Layering original speech with transition-triggered SFX (`whoosh`/`swish`) and custom sound effects (via [sfx_registry.py](file:///d:/AI%20Projects/AI%20Powered%20Reel%20Generator/manifestcut/utils/sfx_registry.py)). *Note: Automatic caption pops are disabled by default to maintain clean audio, while custom text SFX remain fully supported.*
   - **BGM Ducking:** Ducking background music tracks under speech using target thresholds.
4. **Stage 4: Broadcast Loudnorm Normalization (FFmpeg):** A dual-pass broadcast-level normalizer that standardizes audio levels to `-14 LUFS` for maximum platform compliance.

---

## ⏳ Strict Duration Constraints
ManifestCut AI enforces maximum duration limits to ensure compliance with platform limitations (e.g., YouTube Shorts has a strict 60-second limit):
- **LLM Prompt Rules:** System prompts emphasize the target limit so the AI planner acts selectively.
- **Programmatic Fallbacks:** If the AI outputs a plan that exceeds the platform limit, the manifest parser automatically truncates the final clip and discards any trailing clips.
- **Post-Alignment Trim:** Snapping clip boundaries to natural word boundaries can add small safety paddings (+/-0.1s). The aligner applies a final duration check, pruning excess clips or trimming boundaries as a final ceiling check.

## ⚙️ Prerequisites & Environment

Before running the tool, ensure your environment meets the following requirements:

- **Python:** Version 3.10 or higher.
- **FFmpeg:** Handled dynamically! ManifestCut AI binds directly to `imageio_ffmpeg`'s bundled executable. You don't need to configure your system `PATH`.
- **Ollama:** Installed locally on your machine. You must pull the model you intend to use before running the pipeline (e.g., `ollama run gemma3:12b-cloud`).

---

## 🛠️ Installation & Setup

1. **Activate your environment:** Ensure your virtual environment (e.g., `uv`, `venv`, or `conda`) is active.
2. **Install Dependencies:** (Assuming you have a `requirements.txt`)
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: The engine features built-in Monkey Patches for Pillow 10+ ensuring backwards compatibility with MoviePy 1.0.3 without needing downgrades!)*
3. **Set your API Keys:**  
   The transcriber requires a Groq API Key. Create a `.env` file in the root directory of the project and add your key:
   ```env
   GROQ_API_KEY=gsk_your_groq_api_key_here
   ```

---

## 🚀 How to Use the CLI (Operating Modes)

ManifestCut AI is operated through a Command Line Interface. It features two distinct operating modes to maximize efficiency and save LLM credits.

### Mode A: Full Auto (AI Pipeline)
To process a video completely from scratch using Groq transcription and Ollama AI planning:

```bash
python -m manifestcut.cli create podcast_episode.mp4 --platform reels --prompt "Make sure the video contains the best guidance lines or quotes useful for students."
```

### Mode B: Render Only (Resume / Custom Plan)
If you already generated a `current_manifest.json` file and want to tweak it and re-render without burning AI credits (or if you wrote your own plan):

```bash
python -m manifestcut.cli create podcast_episode.mp4 --platform reels --manifest current_manifest.json
```

---

## 🎛️ CLI Commands & Flags Reference

### Command: `create`
**Usage:** `python -m manifestcut.cli create [OPTIONS] VIDEO_PATH`

| Flag | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `VIDEO_PATH` | Positional | **Required** | The path to your long-form source video file (e.g., `input.mp4`). This must come right after `create`. |
| `--manifest` | Option | `None` | Path to an existing `.json` manifest. **Bypasses the transcription and AI planning phases completely.** |
| `--platform` | Option | `tiktok` | The target platform preset. Automatically applies aspect ratio, pacing, and style rules. <br>**Choices:** `tiktok`, `reels`, `shorts`, `linkedin`, `x`. |
| `--prompt` | Option | `None` | Custom instructions for the AI on how to edit the video. (e.g. *"Focus on funny moments"*). |
| `--bgm` | Option | `None` | Path to an optional background music file (e.g., `music.mp3`). The engine automatically ducks the volume when speech is detected. |
| `--output` | Option | `output_reel.mp4`| The output file path for the final rendered video. |
| `--ollama-model`| Option | `gemma3:12b-cloud` | The local Ollama model to use for analyzing the transcript and generating the creative plan. |
| `--caption-style`| Option | *(From Preset)* | Overrides the default caption style. <br>**Choices:** `word_pop` (fast animated words) or `subtitle` (clean blocks). |
| `--no-review` | Flag | `False` | Skips the human-in-the-loop review pause. The engine will automatically approve the AI manifest and render immediately. |

---

## ✋ Human-in-the-Loop Review

By default, the pipeline does **not** render immediately in Mode A. Once the AI generates the editing plan:
1. The script will pause and print a colorful summary of the clips to your terminal.
2. It generates a `current_manifest.json` file in your directory.
3. You can open this JSON file in your code editor, manually adjust the start/end timestamps, tweak the caption words, or remove clips you don't like.
4. Return to your terminal, type `approve`, and press Enter. The engine will then render exactly what is in the JSON file.

---

## 🎨 Assets & Customization

If you want to use custom branding, the engine is built to look in the `assets/` directory before falling back to system defaults.

- **Custom Fonts:** 
  Place a font file named exactly `custom_font.ttf` inside the `assets/fonts/` folder. The dynamic caption generator will automatically prioritize this font over standard Windows fonts (Arial/Segoe).
- **Sound Effects (SFX):**
  Place your `.wav` files into `assets/sfx/` for the engine to utilize during SFX editing passes.

---

## 🛠 Advanced Technical Implementation

**Audio-Video Sync and Integrity**
The `engine/renderer.py` utilizes output-seeking FFmpeg queries (`-i input.mp4 -ss <start> -to <end>`) which enforces frame-accurate decoding to ensure exact timing cuts. To compensate for complex video crossfades (`padding=-0.5`), the audio timeline is mathematically reconstructed track-by-track using `AudioFileClip`'s native duration overlays. This explicit assembly guarantees that audio is never silenced, stretched, or corrupted by internal MoviePy background thread bugs.

**Pillow Sub-Engine**
Because legacy versions of MoviePy (v1.0.3) rely on deprecated attributes like `PIL.Image.ANTIALIAS`, `manifestcut/cli.py` acts as a dynamic polyfill, patching Pillow 10.0+ attributes back into memory before initialization, ensuring seamless rendering without requiring environmental downgrades.
