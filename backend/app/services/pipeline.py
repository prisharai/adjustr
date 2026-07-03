"""Inference pipeline: runs the requested detector over an assessment's
images and persists the structured report.

Model selection is per-assessment. If ``locate_anything`` is requested on a
host without CUDA, the pipeline degrades to the stub backend instead of
failing, and the report is labeled ``mode: "demo"`` so clients can make the
distinction impossible to miss. Detector singletons are cached per backend;
inference is serialized by a lock so concurrent uploads queue rather than
thrash GPU/CPU memory.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings
from app.database import SessionLocal
from app.models import Assessment, AssessmentStatus
from ml.assessment import ALL_QUERIES, build_assessment
from ml.detectors import Detector, create_detector

logger = logging.getLogger(__name__)

AVAILABLE_MODELS = ("locate_anything", "yolov5", "stub")

_detectors: dict[str, Detector] = {}
_detector_lock = threading.Lock()
_inference_lock = threading.Lock()


def cuda_available() -> bool:
    try:
        import torch

        return torch.cuda.is_available()
    except ImportError:
        return False


def resolve_model(requested: str) -> tuple[str, str]:
    """Map a requested model to ``(actual backend, mode)``.

    mode is ``"real"`` for genuine inference and ``"demo"`` when the request
    degraded to the stub backend.
    """
    if requested == "locate_anything" and not cuda_available():
        return "stub", "demo"
    if requested == "stub":
        return "stub", "demo"
    return requested, "real"


def model_catalog() -> list[dict]:
    """Availability info for the frontend's model picker."""
    cuda = cuda_available()
    return [
        {
            "id": "locate_anything",
            "name": "NVIDIA Locate Anything 3B",
            "available": cuda,
            "mode_if_selected": "real" if cuda else "demo",
            "requires": "NVIDIA CUDA GPU (~7 GB VRAM)",
        },
        {
            "id": "yolov5",
            "name": "YOLOv5",
            "available": True,
            "mode_if_selected": "real",
            "requires": None,
        },
    ]


def get_detector(backend: str) -> Detector:
    with _detector_lock:
        if backend not in _detectors:
            kwargs = {}
            if backend == "locate_anything":
                kwargs = {
                    "model_id": settings.locate_anything_model_id,
                    "device": settings.device,
                }
            _detectors[backend] = create_detector(backend, **kwargs)
        return _detectors[backend]


def _annotate_closed_set(report: dict, per_image: list, detector_name: str) -> None:
    """Closed-set COCO detectors (YOLO) have no damage classes, so a bare
    empty report reads as a failure. Explain the limitation and list what the
    model *did* see — this baseline gap is the point of the project."""
    if not detector_name.startswith("yolo"):
        return
    from collections import Counter

    objects = Counter(d.label for _, dets in per_image for d in dets)
    seen = (
        "It did detect: "
        + ", ".join(f"{label} ×{n}" for label, n in objects.most_common(8))
        + "."
        if objects
        else "It detected no objects it recognizes in these photos."
    )
    report["notes"] = [
        f"{detector_name.upper()} is a closed-set COCO object detector with no "
        "property-damage classes, so it usually reports no damage. " + seen,
        "This baseline limitation is what the project addresses — select "
        "NVIDIA Locate Anything 3B for damage-aware analysis, or see the "
        "benchmark for the quantified comparison.",
    ]


def run_assessment(assessment_id: int) -> None:
    """Background task entry point: detect damage in every image, build the
    report, and persist status transitions (processing → completed/failed)."""
    db = SessionLocal()
    try:
        assessment = db.get(Assessment, assessment_id)
        if assessment is None:
            logger.error("Assessment %d vanished before processing", assessment_id)
            return
        assessment.status = AssessmentStatus.PROCESSING
        db.commit()

        requested = assessment.requested_model or settings.detector_backend
        backend, mode = resolve_model(requested)
        if backend != requested:
            logger.info(
                "Assessment %d: %s unavailable on this host, using %s (%s mode)",
                assessment_id, requested, backend, mode,
            )
        detector = get_detector(backend)
        per_image = []
        with _inference_lock:
            for img in assessment.images:
                per_image.append(
                    (img.filename, detector.detect(Path(img.stored_path), ALL_QUERIES))
                )
                assessment.processed_images = len(per_image)
                db.commit()  # progress is polled by the client for its ETA

        assessment.report = build_assessment(
            per_image,
            detector_name=detector.name,
            requested_model=requested,
            mode=mode,
        )
        _annotate_closed_set(assessment.report, per_image, detector.name)
        assessment.status = AssessmentStatus.COMPLETED
        assessment.completed_at = datetime.now(timezone.utc)
        db.commit()
        logger.info(
            "Assessment %d completed: %d findings",
            assessment_id,
            len(assessment.report["findings"]),
        )
    except Exception:
        logger.exception("Assessment %d failed", assessment_id)
        db.rollback()
        assessment = db.get(Assessment, assessment_id)
        if assessment is not None:
            assessment.status = AssessmentStatus.FAILED
            assessment.error = "Inference pipeline error; see server logs."
            db.commit()
    finally:
        db.close()
