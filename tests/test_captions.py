import json
from pathlib import Path
from types import SimpleNamespace
from studio_app.captions import build_word_captions

def test_ass_captions_use_word_timing_and_scene_offsets(tmp_path):
    words=tmp_path/"voice.words.json"
    words.write_text(json.dumps([
        {"text":"Hello","start":0.0,"end":0.4},
        {"text":"world","start":0.45,"end":0.95}
    ]),encoding="utf-8")
    scenes=[
        SimpleNamespace(narration_words_path=str(words),duration=2.0),
        SimpleNamespace(narration_words_path=None,duration=3.0)
    ]
    output=tmp_path/"captions.ass"
    count=build_word_captions(scenes,output)
    content=output.read_text(encoding="utf-8")
    assert count==1
    assert "0:00:00.00" in content
    assert "0:00:00.95" in content
    assert r"{\\k40}Hello" in content
