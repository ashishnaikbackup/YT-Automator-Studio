# YT-Automator Studio

A local-first, AI-assisted YouTube Shorts production studio. The project is designed for modest Windows laptops: editing is handled by FFmpeg, narration uses online Edge TTS by default, and AI model runtimes are optional.

> **Status: early development scaffold.** The repository is not yet a finished video editor. The first milestone is a reliable scene-based production pipeline with real video footage, transparent attribution, and reproducible rendering.

## Product principles

- **Real footage first:** search and download relevant moving video clips; never silently substitute a slideshow.
- **Scene-based editing:** every scene has narration, a visual brief, selected footage, timing, and source metadata.
- **Human approval:** review the storyboard and footage before rendering.
- **Honest licensing:** keep source URLs, creators, license names, and license URLs with every asset. Unclear licensing means the asset is not automatically approved.
- **Low-spec friendly:** no local video-generation model; render sequentially with FFmpeg and conservative defaults.
- **Optional AI:** no Ollama installation is required to launch the app. AI providers are adapters and can be added/selected later.
- **Portable:** local project data, settings, and outputs stay on the user's machine.

## Current first milestone

- Flask local web app and health endpoint.
- Background job manager with status reporting.
- Structured storyboard and scene data models.
- Provider interface with initial Pixabay and Wikimedia Commons video search adapters.
- Asset metadata and attribution manifest model.
- FFmpeg discovery through `imageio-ffmpeg` (no separate FFmpeg install required).
- `.env.example`, Windows launcher, tests, and contributor documentation.

The media providers are deliberately configurable. Pixabay requires a free API key. Wikimedia Commons does not require a key, but each file's license metadata must be inspected. Pexels is not a required dependency; its API key issuance is currently reported as paused in its official API pages.

## Requirements

- Windows 10/11, 64-bit
- Python 3.11 or newer
- Internet connection for media search/download and Edge TTS
- 8 GB RAM supported with conservative render settings
- NVIDIA GPU is optional; the initial renderer uses CPU encoding for predictable compatibility

No Ollama, CUDA toolkit, Node.js, or separate FFmpeg installation is required for the first milestone.

## Quick start (Windows)

1. Install Python 3.11+ from https://www.python.org/downloads/windows/ and enable **Add Python to PATH**.
2. Extract/clone this repository.
3. Double-click `run_windows.bat`.
4. Open http://127.0.0.1:5000.

The launcher creates `.venv`, installs the Python packages, and starts the local app. It does not install Ollama.

For better video search coverage, create a free Pixabay API key and add it to `.env` as `PIXABAY_API_KEY=...`. The app can still start without it; the provider will be reported as unavailable until configured.

## Configuration

Copy `.env.example` to `.env` and configure only what you have:

```env
APP_HOST=127.0.0.1
APP_PORT=5000
PIXABAY_API_KEY=
TTS_PROVIDER=edge
TTS_VOICE=en-US-AndrewMultilingualNeural
VIDEO_MAX_DOWNLOAD_MB=120
RENDER_PRESET=veryfast
RENDER_CRF=25
```

Never commit `.env` or API keys.

## Development

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest
python run.py
```

## Planned production architecture

1. Topic research and source notes.
2. Script generation and factual review.
3. Scene planner (voiceover segments + visual briefs + target durations).
4. Multi-provider footage search and relevance ranking.
5. Human-in-the-loop footage selection.
6. Narration and word-level timing.
7. Timeline assembly: cuts, captions, transitions, music ducking, sound effects.
8. Render validation, attribution report, export.

See [`docs/ROADMAP.md`](docs/ROADMAP.md) and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Legal and licensing note

Provider API terms and each media item's license govern use. A search result is not proof that a file is cleared for every commercial use. The app must preserve attribution and require review where license metadata is missing or ambiguous. Users are responsible for checking rights before publishing.

## License

MIT for the code in this repository. This does not grant rights to third-party media retrieved by the app.
