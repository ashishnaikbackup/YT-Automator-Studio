import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .render import render_project, RenderError


class RenderJobManager:
    """Small local background job manager with restart-visible job records."""

    def __init__(self, workspace: Path, exports: Path):
        self.workspace = Path(workspace)
        self.exports = Path(exports)
        self.exports.mkdir(parents=True, exist_ok=True)
        self.records = self.workspace / "render_jobs"
        self.records.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.jobs = {}
        self._recover_interrupted()

    def _now(self):
        return datetime.now(timezone.utc).isoformat()

    def _write(self, job_id, state):
        path = self.records / (job_id + ".json")
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        temp.replace(path)

    def _recover_interrupted(self):
        for path in self.records.glob("*.json"):
            try:
                state = json.loads(path.read_text(encoding="utf-8"))
                if state.get("status") in {"queued", "rendering", "validating"}:
                    state.update(status="interrupted", phase="interrupted",
                                 error="The app stopped before this render finished.",
                                 updated_at=self._now())
                    self._write(path.stem, state)
            except (OSError, ValueError):
                continue

    def start(self, project):
        job_id = uuid.uuid4().hex
        output_name = job_id[:12] + "_short.mp4"
        state = {
            "id": job_id, "status": "queued", "phase": "queued",
            "progress": 0.0, "created_at": self._now(), "updated_at": self._now(),
            "download_url": None, "manifest_download_url": None, "metadata": None,
            "error": None,
        }
        cancel_event = threading.Event()
        with self.lock:
            self.jobs[job_id] = {"state": state, "cancel": cancel_event}
            self._write(job_id, state)
        thread = threading.Thread(target=self._run, args=(job_id, project, output_name),
                                  name="render-" + job_id[:8], daemon=True)
        thread.start()
        return dict(state)

    def _update(self, job_id, **changes):
        with self.lock:
            entry = self.jobs.get(job_id)
            if not entry:
                path = self.records / (job_id + ".json")
                if not path.is_file():
                    return None
                state = json.loads(path.read_text(encoding="utf-8"))
            else:
                state = entry["state"]
            state.update(changes, updated_at=self._now())
            self._write(job_id, state)
            return dict(state)

    def _run(self, job_id, project, output_name):
        output = self.exports / output_name
        def progress(value, phase):
            self._update(job_id, status="validating" if phase in {"validating", "writing_manifest"} else "rendering",
                         progress=value, phase=phase)
        self._update(job_id, status="rendering", phase="rendering")
        cancel_event = self.jobs[job_id]["cancel"]
        try:
            metadata = render_project(project, output, progress_callback=progress,
                                      cancel_event=cancel_event)
            self._update(job_id, status="complete", phase="complete", progress=1.0,
                         download_url="/api/exports/" + output.name,
                         manifest_download_url="/api/exports/" + output.with_suffix(".sources.json").name,
                         metadata=metadata, error=None)
        except RenderError as exc:
            status = "cancelled" if "cancelled" in str(exc).lower() or cancel_event.is_set() else "failed"
            output.unlink(missing_ok=True)
            output.with_suffix('.sources.json').unlink(missing_ok=True)
            output.with_suffix('.captions.ass').unlink(missing_ok=True)
            self._update(job_id, status=status, phase=status, error=str(exc))
        except Exception as exc:
            output.unlink(missing_ok=True)
            output.with_suffix('.sources.json').unlink(missing_ok=True)
            output.with_suffix('.captions.ass').unlink(missing_ok=True)
            self._update(job_id, status="failed", phase="failed", error=str(exc))

    def get(self, job_id):
        with self.lock:
            entry = self.jobs.get(job_id)
            if entry:
                return dict(entry["state"])
        path = self.records / (job_id + ".json")
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def cancel(self, job_id):
        with self.lock:
            entry = self.jobs.get(job_id)
            if not entry:
                return self.get(job_id)
            state = entry["state"]
            if state["status"] in {"complete", "failed", "cancelled", "interrupted"}:
                return dict(state)
            entry["cancel"].set()
            state.update(status="cancelling", phase="cancelling", updated_at=self._now())
            self._write(job_id, state)
            return dict(state)
