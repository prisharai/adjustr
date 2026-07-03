"""Model selection, availability catalog, and demo fallback labeling."""
from __future__ import annotations

from tests.conftest import make_image_bytes


def _upload(client, model=None):
    data = {"model": model} if model else {}
    return client.post(
        "/api/assessments",
        files=[("files", ("p.jpg", make_image_bytes(), "image/jpeg"))],
        data=data,
    )


def test_model_catalog(client):
    res = client.get("/api/models")
    assert res.status_code == 200
    models = {m["id"]: m for m in res.json()}
    assert models["yolov5"]["available"] is True
    assert models["yolov5"]["mode_if_selected"] == "real"
    # test hosts have no CUDA: LocateAnything must advertise demo fallback
    assert models["locate_anything"]["mode_if_selected"] in ("real", "demo")


def test_locate_anything_falls_back_to_demo_without_gpu(client, monkeypatch):
    from app.services import pipeline

    monkeypatch.setattr(pipeline, "cuda_available", lambda: False)
    created = _upload(client, model="locate_anything").json()
    report = client.get(f"/api/assessments/{created['id']}").json()["report"]
    assert report["meta"]["requested_model"] == "locate_anything"
    assert report["meta"]["detector_backend"] == "stub"
    assert report["meta"]["mode"] == "demo"


def test_unknown_model_rejected(client):
    assert _upload(client, model="gpt-vision").status_code == 400


def test_requested_model_persisted(client):
    created = _upload(client, model="stub").json()
    body = client.get(f"/api/assessments/{created['id']}").json()
    assert body["requested_model"] == "stub"


def test_yolo_report_explains_closed_set_limitation(client):
    created = _upload(client, model="yolov5").json()
    report = client.get(f"/api/assessments/{created['id']}").json()["report"]
    assert report["meta"]["mode"] == "real"
    assert any("closed-set" in n for n in report.get("notes", []))
