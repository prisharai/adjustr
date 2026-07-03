"""Unit tests for the assessment engine and box parsing."""
from __future__ import annotations

from ml.assessment.builder import build_assessment
from ml.assessment.taxonomy import BY_SLUG, Severity
from ml.detectors.base import BoundingBox, RawDetection
from ml.detectors.locate_anything import LocateAnythingDetector


def _det(slug: str, area: float = 0.05, conf: float = 0.9) -> RawDetection:
    side = area**0.5 * 1000
    return RawDetection(
        label=BY_SLUG[slug].query,
        confidence=conf,
        box=BoundingBox(0, 0, side, side),
        image_width=1000,
        image_height=1000,
    )


def test_empty_assessment():
    report = build_assessment([("a.jpg", [])])
    assert report["summary"]["overall_severity"] == "none"
    assert report["findings"] == []
    assert report["summary"]["total_estimated_cost_usd"] == {"low": 0, "high": 0}


def test_merges_same_damage_across_images():
    report = build_assessment(
        [("a.jpg", [_det("water_stain")]), ("b.jpg", [_det("water_stain")])]
    )
    assert len(report["findings"]) == 1
    finding = report["findings"][0]
    assert finding["occurrences"] == 2
    assert {e["image_filename"] for e in finding["evidence"]} == {"a.jpg", "b.jpg"}


def test_severity_scales_with_area():
    small = build_assessment([("a.jpg", [_det("wall_crack", area=0.01)])])
    large = build_assessment([("a.jpg", [_det("wall_crack", area=0.35)])])
    ranks = {s.value: s.rank for s in Severity}
    assert (
        ranks[large["findings"][0]["severity"]] > ranks[small["findings"][0]["severity"]]
    )


def test_cost_increases_with_occurrences():
    one = build_assessment([("a.jpg", [_det("hail_dents")])])
    three = build_assessment(
        [("a.jpg", [_det("hail_dents"), _det("hail_dents"), _det("hail_dents")])]
    )
    assert (
        three["findings"][0]["estimated_cost_usd"]["high"]
        > one["findings"][0]["estimated_cost_usd"]["high"]
    )


def test_findings_sorted_by_severity():
    report = build_assessment(
        [("a.jpg", [_det("gutter_damage", area=0.01), _det("fire_smoke_damage", area=0.4)])]
    )
    severities = [f["severity"] for f in report["findings"]]
    assert severities[0] == "severe" or severities == sorted(
        severities, key=lambda s: Severity(s).rank, reverse=True
    )


def test_unknown_labels_ignored():
    stray = RawDetection(
        label="a cat", confidence=0.9, box=BoundingBox(0, 0, 10, 10),
        image_width=100, image_height=100,
    )
    report = build_assessment([("a.jpg", [stray])])
    assert report["findings"] == []


def test_locate_anything_box_parsing():
    text = "water stain <box><100><200><300><400></box> and <box><0><0><1000><1000></box>"
    boxes = LocateAnythingDetector._parse_boxes(text, width=2000, height=1000)
    assert len(boxes) == 2
    assert boxes[0].x1 == 200 and boxes[0].y1 == 200
    assert boxes[0].x2 == 600 and boxes[0].y2 == 400
    assert boxes[1].x2 == 2000 and boxes[1].y2 == 1000
