from pathlib import Path
import pytest
from studio_app.narration import generate_narration, NarrationError, VOICES

def test_narration_rejects_empty_text(tmp_path):
    with pytest.raises(NarrationError, match="1–5000"):
        generate_narration("  ", "en-US-AriaNeural", tmp_path / "voice.mp3")

def test_narration_rejects_unknown_voice(tmp_path):
    with pytest.raises(NarrationError, match="supported voice"):
        generate_narration("Hello", "not-a-real-voice", tmp_path / "voice.mp3")

def test_narration_rejects_unsupported_rate(tmp_path):
    with pytest.raises(NarrationError, match="speech rate"):
        generate_narration("Hello", next(iter(VOICES)), tmp_path / "voice.mp3", "+99%")

def test_narration_captures_word_boundaries(tmp_path, monkeypatch):
    import studio_app.narration as module
    class FakeCommunicate:
        def __init__(self, text, voice, rate):
            assert text == "Hello world"
            assert voice == "en-US-AriaNeural"
        async def stream(self):
            yield {"type":"audio","data":b"x"*1500}
            yield {"type":"WordBoundary","data":{"text":"Hello","offset":0,"duration":4_000_000}}
            yield {"type":"WordBoundary","data":{"text":"world","offset":4_500_000,"duration":5_000_000}}
    monkeypatch.setattr(module.edge_tts, "Communicate", FakeCommunicate)
    target=tmp_path / "voice.mp3"
    result=generate_narration(" Hello   world ", "en-US-AriaNeural", target)
    assert result["audio_path"] == target
    assert result["words"][0] == {"text":"Hello","start":0.0,"end":0.4}
    assert result["words"][1] == {"text":"world","start":0.45,"end":0.95}
    assert result["words_path"].is_file()
