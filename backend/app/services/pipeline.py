"""Inference pipeline: runs the detector over an assessment's images and
persists the structured report.

Executed as a FastAPI background task. The detector singleton is process-wide
(model weights load once); inference itself is synchronous and serialized by
a lock so concurrent uploads queue rather than thrash GPU/CPU memory.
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

_detector: Detector | None = None
_detector_lock = threading.Lock()
_inference_lock = threading.Lock()


def get_detector() -> Detector:
    global _detector
    with _detector_lock:
        if _detector is None:
            kwargs = {}
            if settings.detector_backend == "locate_anything":
                kwargs = {
                    "model_id": settings.locate_anything_model_id,
                    "device": settings.device,
                }
            _detector = create_detector(settings.detector_backend, **kwargs)
        return _detector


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

        detector = get_detector()
        with _inference_lock:
            per_image = [
                (img.filename, detector.detect(Path(img.stored_path), ALL_QUERIES))
                for img in assessment.images
            ]

        assessment.report = build_assessment(per_image, detector_name=detector.name)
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
