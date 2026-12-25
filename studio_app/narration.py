import asyncio
from pathlib import Path
import re
import edge_tts

VOICES = {
    "en-US-AriaNeural", "en-US-GuyNeural", "en-US-JennyNeural",
    "en-GB-SoniaNeural", "en-GB-RyanNeural", "en-IN-NeerjaNeural",
    "en-IN-PrabhatNeural", "hi-IN-SwaraNeural", "hi-IN-MadhurNeural",
}

class NarrationError(RuntimeError):
    pass

def generate_narration(text: str, voice: str, output: Path, rate: str = "+0%"):
    text = re.sub(r"\\s+", " ", text).strip()
    if not text or len(text) > 5000:
        raise NarrationError("Narration must contain 1–5000 characters.")
    if voice not in VOICES:
        raise NarrationError("Choose a supported voice from the Studio voice list.")
    if rate not in {"-15%", "-10%", "-5%", "+0%", "+5%", "+10%", "+15%"}:
        raise NarrationError("Unsupported speech rate.")
    async def run():
        await edge_tts.Communicate(text, voice, rate=rate).save(str(output))
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        asyncio.run(run())
        if not output.is_file() or output.stat().st_size < 1000:
            raise NarrationError("The speech service returned an empty audio file.")
        return output
    except NarrationError:
        raise
    except Exception as exc:
        output.unlink(missing_ok=True)
        raise NarrationError(f"Narration generation failed: {exc}") from exc
