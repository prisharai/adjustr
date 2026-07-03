"""End-to-end API tests against the stub detector backend."""
from __future__ import annotations

from tests.conftest import make_image_bytes


def _upload(client, n=3):
    files = [
        ("files", (f"photo_{i}.jpg", make_image_bytes(color=(i * 40, 60, 90)), "image/jpeg"))
        for i in range(n)
    ]
    return client.post("/api/assessments", files=files)


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["detector_backend"] == "stub"


def test_multi_image_assessment_lifecycle(client):
    res = _upload(client, n=3)
    assert res.status_code == 202
    body = res.json()
    assert body["image_count"] == 3

    # TestClient runs background tasks before returning, so it's completed.
    res = client.get(f"/api/assessments/{body['id']}")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "completed"
    assert len(data["images"]) == 3

    report = data["report"]
    assert report["summary"]["images_analyzed"] == 3
    assert report["summary"]["total_estimated_cost_usd"]["low"] >= 0
    for finding in report["findings"]:
        assert finding["severity"] in {"minor", "moderate", "major", "severe"}
        assert finding["estimated_cost_usd"]["low"] <= finding["estimated_cost_usd"]["high"]
        assert finding["evidence"], "every finding must cite image evidence"
        assert finding["next_steps"]


def test_rejects_non_image(client):
    res = client.post(
        "/api/assessments",
        files=[("files", ("evil.jpg", b"not an image", "image/jpeg"))],
    )
    assert res.status_code == 422


def test_rejects_bad_extension(client):
    res = client.post(
        "/api/assessments",
        files=[("files", ("clip.mp4", make_image_bytes(), "video/mp4"))],
    )
    assert res.status_code == 422


def test_rejects_too_many_images(client):
    res = _upload(client, n=16)
    assert res.status_code == 400


def test_404_for_missing_assessment(client):
    assert client.get("/api/assessments/9999").status_code == 404


def test_list_and_delete(client):
    created = _upload(client, n=1).json()
    assert any(a["id"] == created["id"] for a in client.get("/api/assessments").json())
    assert client.delete(f"/api/assessments/{created['id']}").status_code == 204
    assert client.get(f"/api/assessments/{created['id']}").status_code == 404
