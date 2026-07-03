"""Inference backends. Select via ``DETECTOR_BACKEND`` (see app.config)."""
from __future__ import annotations

from ml.detectors.base import BoundingBox, Detector, RawDetection


def create_detector(backend: str, **kwargs) -> Detector:
    """Factory keyed by config value; imports lazily so optional heavy
    dependencies are only required for the backend actually in use."""
    if backend == "locate_anything":
        from ml.detectors.locate_anything import LocateAnythingDetector

        return LocateAnythingDetector(**kwargs)
    if backend in ("yolov5", "yolov8"):
        from ml.detectors.yolo import YoloDetector

        kwargs.setdefault(
            "model_path", "yolov5nu.pt" if backend == "yolov5" else "yolov8n.pt"
        )
        return YoloDetector(name=backend, **kwargs)
    if backend == "stub":
        from ml.detectors.stub import StubDetector

        return StubDetector()
    raise ValueError(f"Unknown detector backend: {backend!r}")


__all__ = ["BoundingBox", "Detector", "RawDetection", "create_detector"]
