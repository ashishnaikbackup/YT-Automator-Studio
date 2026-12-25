import asyncio
import json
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
    words = []
    async def run():
        communicate = edge_tts.Communicate(text, voice, rate=rate)
        with output.open("wb") as audio_file:
            async for message in communicate.stream():
                if message["type"] == "audio":
                    audio_file.write(message["data"])
                elif message["type"] == "WordBoundary":
                    data = message["data"]
                    words.append({
                        "text": data["text"],
                        "start": round(data["offset"] / 10_000_000, 4),
                        "end": round((data["offset"] + data["duration"]) / 10_000_000, 4),
                    })
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        asyncio.run(run())
        if not output.is_file() or output.stat().st_size < 1000:
            raise NarrationError("The speech service returned an empty audio file.")
        if not words:
            raise NarrationError("The speech service returned no word timing data; narration was not accepted.")
        words_path = output.with_suffix(".words.json")
        words_path.write_text(json.dumps(words, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"audio_path": output, "words_path": words_path, "words": words}
    except NarrationError:
        output.unlink(missing_ok=True)
        raise
    except Exception as exc:
        output.unlink(missing_ok=True)
        raise NarrationError(f"Narration generation failed: {exc}") from exc
