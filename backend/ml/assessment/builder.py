"""Turns raw multi-image detections into a structured damage assessment.

Aggregation model: detections of the same damage type across all uploaded
images are merged into one *finding* (the adjuster-facing unit), with each
contributing detection kept as evidence. Severity is scored per finding from
detection extent (area) and frequency, then costs are estimated per
occurrence from the taxonomy's ranges.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from statistics import mean
from typing import Sequence

from ml.assessment.taxonomy import BY_QUERY, DamageType, Severity
from ml.detectors.base import RawDetection

# Fraction of image area covered by a detection → severity contribution.
_AREA_THRESHOLDS = ((0.30, 3), (0.12, 2), (0.04, 1), (0.0, 0))
# Number of distinct occurrences → severity bump.
_COUNT_BUMP = ((6, 1), (0, 0))

_SEVERITY_ORDER = list(Severity)


@dataclass
class Evidence:
    image_index: int
    image_filename: str
    confidence: float
    box: dict[str, float]
    area_fraction: float


@dataclass
class Finding:
    damage_type: DamageType
    severity: Severity
    confidence: float
    evidence: list[Evidence] = field(default_factory=list)
    severity_overrides: list[Severity | None] = field(default_factory=list)

    @property
    def occurrence_count(self) -> int:
        return len(self.evidence)

    @property
    def estimated_cost(self) -> tuple[int, int]:
        low, high = self.damage_type.cost_ranges[self.severity]
        # Additional occurrences add marginal (not full) cost.
        extra = max(0, self.occurrence_count - 1)
        return (int(low * (1 + 0.35 * extra)), int(high * (1 + 0.35 * extra)))

    def to_dict(self) -> dict:
        low, high = self.estimated_cost
        return {
            "damage_type": self.damage_type.slug,
            "description": self.damage_type.query,
            "peril": self.damage_type.peril.value,
            "component": self.damage_type.component.value,
            "severity": self.severity.value,
            "confidence": round(self.confidence, 3),
            "occurrences": self.occurrence_count,
            "estimated_cost_usd": {"low": low, "high": high},
            "next_steps": list(self.damage_type.next_steps),
            "evidence": [
                {
                    "image_index": e.image_index,
                    "image_filename": e.image_filename,
                    "confidence": round(e.confidence, 3),
                    "bounding_box": e.box,
                    "area_fraction": round(e.area_fraction, 4),
                }
                for e in self.evidence
            ],
        }


def _score_severity(area_fractions: Sequence[float], count: int) -> Severity:
    peak_area = max(area_fractions, default=0.0)
    score = next(pts for threshold, pts in _AREA_THRESHOLDS if peak_area >= threshold)
    score += next(pts for threshold, pts in _COUNT_BUMP if count >= threshold)
    return _SEVERITY_ORDER[min(score, len(_SEVERITY_ORDER) - 1)]


def build_assessment(
    detections_per_image: Sequence[tuple[str, Sequence[RawDetection]]],
    detector_name: str = "unknown",
    requested_model: str | None = None,
    mode: str = "real",
) -> dict:
    """Build the structured assessment report.

    Args:
        detections_per_image: ordered ``(filename, detections)`` pairs, one
            per uploaded image.
        detector_name: backend that actually produced the detections.
        requested_model: model the user asked for (may differ when the
            request degraded to the stub backend).
        mode: ``"real"`` for genuine inference, ``"demo"`` for stub output —
            surfaced so clients can never mistake demo results for real ones.
    """
    findings_by_slug: dict[str, Finding] = {}

    for image_index, (filename, detections) in enumerate(detections_per_image):
        for det in detections:
            damage_type = BY_QUERY.get(det.label)
            if damage_type is None:
                continue  # detection outside the damage taxonomy
            area_fraction = det.box.normalized_area(det.image_width, det.image_height)
            finding = findings_by_slug.setdefault(
                damage_type.slug,
                Finding(damage_type=damage_type, severity=Severity.MINOR, confidence=0.0),
            )
            raw_override = det.metadata.get("severity")
            finding.severity_overrides.append(
                Severity(raw_override) if raw_override else None
            )
            finding.evidence.append(
                Evidence(
                    image_index=image_index,
                    image_filename=filename,
                    confidence=det.confidence,
                    box=det.box.as_dict(),
                    area_fraction=area_fraction,
                )
            )

    for finding in findings_by_slug.values():
        # Hand-verified (curated) detections may carry an explicit severity;
        # the area heuristic assumes room-scale photos and overrates close-ups.
        overrides = [s for s in finding.severity_overrides if s is not None]
        if overrides:
            finding.severity = max(overrides, key=lambda s: s.rank)
        else:
            finding.severity = _score_severity(
                [e.area_fraction for e in finding.evidence], finding.occurrence_count
            )
        finding.confidence = mean(e.confidence for e in finding.evidence)

    findings = sorted(
        findings_by_slug.values(),
        key=lambda f: (f.severity.rank, f.estimated_cost[1]),
        reverse=True,
    )

    total_low = sum(f.estimated_cost[0] for f in findings)
    total_high = sum(f.estimated_cost[1] for f in findings)
    overall = max((f.severity for f in findings), key=lambda s: s.rank, default=None)

    # De-duplicated, order-preserving action list across findings.
    next_steps: list[str] = []
    for f in findings:
        for step in f.damage_type.next_steps:
            if step not in next_steps:
                next_steps.append(step)

    return {
        "meta": {
            "detector_backend": detector_name,
            "requested_model": requested_model or detector_name,
            "mode": mode,
        },
        "summary": {
            "overall_severity": overall.value if overall else "none",
            "total_estimated_cost_usd": {"low": total_low, "high": total_high},
            "perils_identified": sorted({f.damage_type.peril.value for f in findings}),
            "components_affected": sorted({f.damage_type.component.value for f in findings}),
            "images_analyzed": len(detections_per_image),
            "total_detections": sum(f.occurrence_count for f in findings),
            "average_confidence": round(
                mean(f.confidence for f in findings), 3
            ) if findings else 0.0,
        },
        "findings": [f.to_dict() for f in findings],
        "recommended_next_steps": next_steps,
        "disclaimer": (
            "Automated preliminary assessment from photos. Cost figures are "
            "national-average ranges per damage type and are not a substitute "
            "for an on-site inspection or a carrier-approved estimate."
        ),
    }
