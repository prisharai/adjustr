"""Legacy YOLOv8 backend.

Kept for benchmarking against LocateAnything. YOLOv8 is a closed-set COCO
detector: it cannot detect damage classes directly, so the original system
mapped generic object classes onto damage types heuristically. The benchmark
in ``backend/benchmarks`` quantifies exactly what that costs in recall.
"""
from __future__ import annotations

import logging
from functools import cached_property
from pathlib import Path
from typing import Sequence

from ml.detectors.base import BoundingBox, Detector, RawDetection

logger = logging.getLogger(__name__)


class YoloDetector(Detector):
    """Closed-set COCO detector; ``name`` distinguishes the YOLOv5 runtime
    option from the YOLOv8 benchmark arm (same ultralytics loader)."""

    def __init__(
        self,
        model_path: str = "yolov8n.pt",
        confidence_threshold: float = 0.25,
        name: str = "yolov8",
    ):
        self.name = name
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold

    @cached_property
    def _model(self):
        from ultralytics import YOLO  # dev dependency; benchmark-only

        logger.info("Loading YOLOv8 weights: %s", self.model_path)
        return YOLO(self.model_path)

    def warmup(self) -> None:
        _ = self._model

    def detect(self, image_path: Path, labels: Sequence[str]) -> list[RawDetection]:
        results = self._model.predict(
            source=str(image_path), conf=self.confidence_threshold, verbose=False
        )
        result = results[0]
        height, width = result.orig_shape
        detections: list[RawDetection] = []
        if result.boxes is None:
            return detections
        for box in result.boxes:
            x1, y1, x2, y2 = (float(v) for v in box.xyxy[0].tolist())
            detections.append(
                RawDetection(
                    label=result.names[int(box.cls[0])],
                    confidence=float(box.conf[0]),
                    box=BoundingBox(x1=x1, y1=y1, x2=x2, y2=y2),
                    image_width=int(width),
                    image_height=int(height),
                    metadata={"model": self.model_path},
                )
            )
        return detections
