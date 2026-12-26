import os

import pytest

from studio_app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    exports = tmp_path / "exports"
    monkeypatch.setenv("STUDIO_WORK_DIR", str(workspace))
    monkeypatch.setenv("STUDIO_EXPORT_DIR", str(exports))
    app = create_app({"TESTING": True})
    return app.test_client(), app, workspace, exports


def valid_project(media_path):
    return {
        "title": "Route test",
        "scenes": [{
            "id": "scene-1",
            "visual_query": "test footage",
            "duration": 2,
            "asset": {
                "provider": "fixture",
                "provider_id": "one",
                "title": "Fixture video",
                "page_url": "https://example.org/source",
                "download_url": "https://example.org/video.mp4",
                "local_path": str(media_path),
            },
        }],
    }


def test_health_endpoint(client):
    test_client, _, _, _ = client
    response = test_client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_render_rejects_invalid_project_payload(client):
    test_client, _, _, _ = client
    response = test_client.post("/api/project/render", json={"project": {"title": "Missing scenes"}})
    assert response.status_code == 400


def test_render_requires_downloaded_media_inside_workspace(client, tmp_path):
    test_client, _, workspace, _ = client
    outside = tmp_path / "outside.mp4"
    outside.write_bytes(b"fixture")
    response = test_client.post("/api/project/render", json={"project": valid_project(outside)})
    assert response.status_code == 400
    assert "outside" in response.get_json()["error"].lower()


def test_render_rejects_missing_scene_media(client):
    test_client, _, _, _ = client
    project = valid_project("/not/inside/library.mp4")
    response = test_client.post("/api/project/render", json={"project": project})
    assert response.status_code == 400


def test_render_queues_valid_project_and_status_routes_work(client, monkeypatch):
    test_client, app, workspace, _ = client
    media = workspace / "media" / "fixture.mp4"
    media.parent.mkdir(parents=True)
    media.write_bytes(b"video")
    queued = {
        "id": "a" * 32, "status": "queued", "phase": "queued",
        "progress": 0.0, "download_url": None,
    }

    class FakeJobs:
        def start(self, project):
            assert project.title == "Route test"
            return queued

        def get(self, job_id):
            return {"id": job_id, "status": "complete"}

        def cancel(self, job_id):
            return {"id": job_id, "status": "cancelling"}

    app.extensions["render_jobs"] = FakeJobs()
    response = test_client.post("/api/project/render", json={"project": valid_project(media)})
    assert response.status_code == 202
    assert response.get_json()["id"] == "a" * 32
    status = test_client.get("/api/render/" + "a" * 32)
    assert status.status_code == 200
    assert status.get_json()["status"] == "complete"
    cancelled = test_client.post("/api/render/" + "a" * 32 + "/cancel")
    assert cancelled.status_code == 200
    assert cancelled.get_json()["status"] == "cancelling"


def test_render_status_and_cancel_validate_job_ids(client):
    test_client, _, _, _ = client
    assert test_client.get("/api/render/not-a-job").status_code == 400
    assert test_client.post("/api/render/not-a-job/cancel").status_code == 400
    assert test_client.get("/api/render/" + "b" * 32).status_code == 404


def test_export_route_rejects_path_traversal(client):
    test_client, _, _, _ = client
    assert test_client.get("/api/exports/..%2Fsecret.txt").status_code in {400, 404}
