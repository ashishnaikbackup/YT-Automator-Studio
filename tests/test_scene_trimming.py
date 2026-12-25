import pytest
from pydantic import ValidationError
from studio_app.models import Scene


def make_scene(**overrides):
    data = {
        "id": "scene-1",
        "visual_query": "ocean waves",
        "duration": 5,
    }
    data.update(overrides)
    return Scene.model_validate(data)


def test_trim_range_sets_output_duration():
    scene = make_scene(trim_start=2.5, trim_end=8.0)
    assert scene.trim_start == 2.5
    assert scene.trim_end == 8.0
    assert scene.duration == 5.5


def test_trim_range_rejects_end_before_start():
    with pytest.raises(ValidationError, match="Trim end must be greater"):
        make_scene(trim_start=8, trim_end=7)


def test_trim_range_rejects_more_than_thirty_seconds():
    with pytest.raises(ValidationError, match="cannot exceed 30"):
        make_scene(trim_start=0, trim_end=31)


def test_default_trim_starts_at_zero_and_keeps_duration():
    scene = make_scene()
    assert scene.trim_start == 0
    assert scene.trim_end is None
    assert scene.duration == 5
