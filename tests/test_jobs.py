import json
import threading
import time

import studio_app.jobs as jobs_module
from studio_app.jobs import RenderJobManager


def wait_for(manager, job_id, expected, timeout=3):
    deadline = time.time() + timeout
    while time.time() < deadline:
        state = manager.get(job_id)
        if state and state["status"] == expected:
            return state
        time.sleep(0.01)
    raise AssertionError(f"Job did not reach {expected}: {manager.get(job_id)}")


def test_job_manager_persists_completion_and_download_links(tmp_path, monkeypatch):
    def fake_render(project, output, progress_callback=None, cancel_event=None):
        if progress_callback:
            progress_callback(0.5, "rendering")
            progress_callback(1.0, "complete")
        output.write_bytes(b"x" * 2048)
        manifest = output.with_suffix(".sources.json")
        manifest.write_text("{}", encoding="utf-8")
        return {"path": str(output), "decode_validation": "passed"}

    monkeypatch.setattr(jobs_module, "render_project", fake_render)
    manager = RenderJobManager(tmp_path / "workspace", tmp_path / "exports")
    initial = manager.start(object())
    final = wait_for(manager, initial["id"], "complete")
    assert final["progress"] == 1.0
    assert final["download_url"].endswith("_short.mp4")
    saved = json.loads((tmp_path / "workspace" / "render_jobs" / (initial["id"] + ".json")).read_text())
    assert saved["status"] == "complete"


def test_job_manager_cancel_marks_job_cancelled(tmp_path, monkeypatch):
    started = threading.Event()

    def fake_render(project, output, progress_callback=None, cancel_event=None):
        started.set()
        while not cancel_event.is_set():
            time.sleep(0.01)
        raise jobs_module.RenderError("Render cancelled")

    monkeypatch.setattr(jobs_module, "render_project", fake_render)
    manager = RenderJobManager(tmp_path / "workspace", tmp_path / "exports")
    job = manager.start(object())
    assert started.wait(2)
    manager.cancel(job["id"])
    final = wait_for(manager, job["id"], "cancelled")
    assert "cancelled" in final["error"].lower()


def test_job_manager_marks_orphaned_jobs_interrupted(tmp_path):
    records = tmp_path / "workspace" / "render_jobs"
    records.mkdir(parents=True)
    (records / "a" * 0 if False else records / ("a" * 32 + ".json")).write_text(
        json.dumps({"id": "a" * 32, "status": "rendering", "progress": 0.3}),
        encoding="utf-8",
    )
    manager = RenderJobManager(tmp_path / "workspace", tmp_path / "exports")
    state = manager.get("a" * 32)
    assert state["status"] == "interrupted"
    assert state["progress"] == 0.3
