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

def test_narration_generates_audio_with_client_stub(tmp_path, monkeypatch):
    import studio_app.narration as module
    class FakeCommunicate:
        def __init__(self, text, voice, rate):
            assert text == "Hello world"
            assert voice == "en-US-AriaNeural"
        async def save(self, path):
            Path(path).write_bytes(b"x" * 1500)
    monkeypatch.setattr(module.edge_tts, "Communicate", FakeCommunicate)
    target=tmp_path / "voice.mp3"
    assert generate_narration(" Hello   world ", "en-US-AriaNeural", target) == target
    assert target.stat().st_size == 1500
