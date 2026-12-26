import subprocess

import pytest
from studio_app.models import Project, Scene, VideoAsset
from studio_app.render import ffmpeg_path, render_project


def test_real_ffmpeg_render_validates_export_metadata(tmp_path):
    ffmpeg = ffmpeg_path()
    source = tmp_path / "source.mp4"
    create = subprocess.run([
        ffmpeg, "-y", "-f", "lavfi", "-i",
        "color=c=navy:s=320x568:r=30:d=1",
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", str(source),
    ], capture_output=True, text=True, timeout=60)
    if create.returncode:
        pytest.skip("Bundled FFmpeg does not provide the required lavfi/libx264 test encoders")
    asset = VideoAsset(
        provider="test", provider_id="fixture", title="Synthetic test footage",
        page_url="https://example.org/source", download_url="https://example.org/video.mp4",
        local_path=str(source), creator="Test", license_name="Test fixture",
    )
    project = Project(title="Render integration test", scenes=[
        Scene(id="scene-1", visual_query="synthetic color", duration=1, asset=asset)
    ])
    output = tmp_path / "exports" / "test.mp4"
    progress = []
    metadata = render_project(project, output, progress_callback=lambda value, phase: progress.append((value, phase)))
    assert output.is_file() and output.stat().st_size > 1024
    assert metadata["decode_validation"] == "passed"
    assert metadata["metadata_validation"] == "passed"
    assert metadata["width"] == 1080 and metadata["height"] == 1920
    assert metadata["video_stream"].find("1080x1920") >= 0
    assert "h264" in metadata["video_stream"].lower()
    assert "aac" in metadata["audio_stream"].lower()
    assert abs(metadata["actual_duration"] - 1) <= 0.75
    assert progress[-1] == (1.0, "complete")
    assert output.with_suffix(".sources.json").is_file()
