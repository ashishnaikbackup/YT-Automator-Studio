`# YT-Automator Studio

A local-first YouTube Shorts production studio designed around real moving video footage, scene-based editing, and low-cost tools.

## Current status
The repository now contains a new video-first backend foundation, initial Pixabay and Wikimedia Commons video search adapters, bounded downloads, a basic footage review page, scene data models, and a vertical MP4 renderer with optional per-scene neural narration, word-timed captions, background music with fades and narration ducking, per-scene sound effects with timing/volume controls, export decode validation, and a JSON source-attribution manifest. Generate speech with Edge's hosted neural voices (internet required; no API key or local model), capture provider-supplied word-boundary timings, preview each scene's audio, and burn timed karaoke-style captions into the rendered MP4. Scenes without generated narration remain silent. The app also includes a source-grounded research desk that turns creator-supplied claims, excerpts, and URLs into editable evidence cards. It explicitly labels these drafts unverified: it does not fetch sources or independently fact-check them. This remains an early production foundation, not the completed Shorts studio.

Still required before release: automated source retrieval and independent claim verification, richer script editing and scene transfer into the timeline, caption style controls and validation across multiple voices/languages, render progress/cancellation/recovery, stronger output metadata checks, broader integration tests, and end-to-end playback validation on Windows. Scene trim controls, title overlays, fade-from-black transitions, sound-effect tracks, and attribution manifest export are implemented in the current foundation.

## Windows setup (when ready to test)
- Windows 10/11 64-bit
- Python 3.11+
- Internet connection

Run `run_windows.bat`. It creates a virtual environment, installs the dependencies, and starts the app at http://127.0.0.1:5050. No Ollama or CUDA installation is required for the current milestone. Neural narration uses Microsoft's Edge TTS service and therefore requires an internet connection; voice availability and service terms may change. The bundled `imageio-ffmpeg` package supplies the FFmpeg executable used by the renderer.

Wikimedia Commons search is keyless. Pixabay video search requires a free API key in `.env` as `PIXABAY_API_KEY=...`.

## Development checks
```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python -m compileall studio_app run.py
python -m pytest
```

## Rights and publishing
Every selected asset must retain its original source page, creator, and license metadata. Search results are not automatic permission to publish. Verify the individual license and commercial-use conditions before using footage in monetized content. MIT applies to this repository's code only, not third-party footage.

The original still-image generator is archived under `legacy_v1/` and is not the new Studio engine.

See `docs/PRODUCTION_PLAN.md` and `docs/ROADMAP.md` for the production workflow and release gates.
`