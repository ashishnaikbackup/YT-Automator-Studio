import pytest
from pydantic import ValidationError
from studio_app.models import Project


def base_project(**overrides):
    data = {
        "title": "Test Short",
        "scenes": [{
            "id": "scene-1",
            "visual_query": "ocean",
            "duration": 5,
        }],
    }
    data.update(overrides)
    return Project.model_validate(data)


def test_music_defaults_are_safe_and_subtle():
    project = base_project()
    assert project.music_path is None
    assert project.music_volume == 0.22
    assert project.music_ducking is True


@pytest.mark.parametrize("volume", [-0.1, 1.1])
def test_music_volume_must_be_between_zero_and_one(volume):
    with pytest.raises(ValidationError):
        base_project(music_volume=volume)


def test_music_fade_durations_are_bounded():
    with pytest.raises(ValidationError):
        base_project(music_fade_in=11)
    with pytest.raises(ValidationError):
        base_project(music_fade_out=-1)


def test_music_can_be_disabled():
    project = base_project(music_ducking=False, music_volume=0)
    assert project.music_ducking is False
    assert project.music_volume == 0


def test_scene_sound_effect_defaults_and_bounds():
    project = base_project()
    scene = project.scenes[0]
    assert scene.sound_effect_path is None
    assert scene.sound_effect_volume == 0.55
    assert scene.sound_effect_offset == 0
    with pytest.raises(ValidationError):
        base_project(scenes=[{
            "id": "scene-1", "visual_query": "ocean", "duration": 5,
            "sound_effect_volume": 1.2,
        }])


def test_sound_effect_offset_must_fit_inside_scene():
    with pytest.raises(ValidationError):
        base_project(scenes=[{
            "id": "scene-1", "visual_query": "ocean", "duration": 5,
            "sound_effect_offset": 5,
        }])


def test_sound_effect_offset_is_checked_against_trimmed_scene_duration():
    with pytest.raises(ValidationError):
        base_project(scenes=[{
            "id": "scene-1", "visual_query": "ocean", "duration": 10,
            "trim_start": 2, "trim_end": 6, "sound_effect_offset": 4,
        }])


def test_scene_title_overlay_is_optional_and_limited():
    project = base_project()
    assert project.scenes[0].title_overlay == ""
    with pytest.raises(ValidationError):
        base_project(scenes=[{
            "id": "scene-1", "visual_query": "ocean", "duration": 5,
            "title_overlay": "x" * 81,
        }])


def test_scene_transition_defaults_to_cut_and_accepts_fade():
    assert base_project().scenes[0].transition_in == "cut"
    project = base_project(scenes=[{
        "id": "scene-1", "visual_query": "ocean", "duration": 5,
        "transition_in": "fade",
    }])
    assert project.scenes[0].transition_in == "fade"


def test_scene_transition_rejects_unknown_values():
    with pytest.raises(ValidationError):
        base_project(scenes=[{
            "id": "scene-1", "visual_query": "ocean", "duration": 5,
            "transition_in": "wipe",
        }])
