"""The bundled demo images must produce their curated (verified) findings."""
from __future__ import annotations

from pathlib import Path

import pytest

from ml.assessment import ALL_QUERIES
from ml.assessment.taxonomy import BY_SLUG
from ml.detectors.stub import StubDetector

DEMO_DIR = Path(__file__).resolve().parents[2] / "frontend" / "public" / "demo"

EXPECTED = {
    "demo_water_ceiling.jpg": {"water_stain"},
    "demo_mold.jpg": {"mold_growth"},
    "demo_wall_crack.jpg": {"wall_crack"},
    "demo_roof_shingles.jpg": {"roof_shingle_damage"},
    "demo_broken_window.jpg": {"broken_window", "peeling_paint"},
}


@pytest.mark.parametrize("filename,expected_slugs", EXPECTED.items())
def test_demo_image_curated_detections(filename, expected_slugs):
    path = DEMO_DIR / filename
    if not path.exists():
        pytest.skip("demo assets not present")
    detections = StubDetector().detect(path, ALL_QUERIES)
    got = {slug for slug in BY_SLUG if BY_SLUG[slug].query in {d.label for d in detections}}
    assert got == expected_slugs
    assert all(d.confidence >= 0.85 for d in detections)
    assert all(d.metadata["model"] == "stub-curated" for d in detections)


def test_report_carries_detector_backend():
    from ml.assessment.builder import build_assessment

    report = build_assessment([("a.jpg", [])], detector_name="stub")
    assert report["meta"]["detector_backend"] == "stub"
