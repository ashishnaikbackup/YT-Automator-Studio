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
    assert r"{\k40}Hello" in content


def test_scene_title_overlay_is_emitted_with_fade_tags(tmp_path):
    scene = SimpleNamespace(
        narration_words_path=None,
        duration=3.0,
        title_overlay="A clear title",
    )
    output = tmp_path / "title.ass"
    count = build_word_captions([scene], output)
    rendered = output.read_text(encoding="utf-8")
    assert count == 1
    assert "Style: Title" in rendered
    assert r"{\\fad(220,180)}A clear title" in rendered


def test_scene_without_title_overlay_remains_supported(tmp_path):
    scene = SimpleNamespace(narration_words_path=None, duration=2.0)
    output = tmp_path / "empty.ass"
    assert build_word_captions([scene], output) == 0
