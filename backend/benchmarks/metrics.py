"""Detection metrics: IoU matching, per-class AP@IoU, mAP, recall, latency.

Self-contained (no pycocotools) so the benchmark runs anywhere the backend
runs. Matching follows standard COCO/PASCAL protocol: detections sorted by
confidence, greedily matched to the unmatched ground-truth box with the
highest IoU above the threshold.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from statistics import mean
from typing import Sequence


@dataclass(frozen=True)
class GroundTruth:
    image_id: str
    label: str
    box: tuple[float, float, float, float]  # x1, y1, x2, y2


@dataclass(frozen=True)
class Prediction:
    image_id: str
    label: str
    confidence: float
    box: tuple[float, float, float, float]


@dataclass
class ClassMetrics:
    ap: float
    recall: float
    precision: float
    num_gt: int
    num_pred: int


@dataclass
class BenchmarkResult:
    backend: str
    per_class: dict[str, ClassMetrics] = field(default_factory=dict)
    latencies_s: list[float] = field(default_factory=list)

    @property
    def map50(self) -> float:
        return mean(m.ap for m in self.per_class.values()) if self.per_class else 0.0

    @property
    def mean_recall(self) -> float:
        return mean(m.recall for m in self.per_class.values()) if self.per_class else 0.0

    @property
    def mean_latency_s(self) -> float:
        return mean(self.latencies_s) if self.latencies_s else 0.0


def iou(a: Sequence[float], b: Sequence[float]) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def _average_precision(tp_flags: list[bool], num_gt: int) -> float:
    """101-point interpolated AP over a ranked TP/FP list (COCO style)."""
    if num_gt == 0:
        return 0.0
    precisions, recalls = [], []
    tp = fp = 0
    for is_tp in tp_flags:
        tp += is_tp
        fp += not is_tp
        precisions.append(tp / (tp + fp))
        recalls.append(tp / num_gt)
    ap = 0.0
    for threshold in (i / 100 for i in range(101)):
        candidates = [p for p, r in zip(precisions, recalls) if r >= threshold]
        ap += max(candidates, default=0.0) / 101
    return ap


def evaluate_class(
    predictions: list[Prediction],
    ground_truths: list[GroundTruth],
    iou_threshold: float = 0.5,
) -> ClassMetrics:
    """Evaluate one class across the whole dataset."""
    gt_by_image: dict[str, list[GroundTruth]] = {}
    for gt in ground_truths:
        gt_by_image.setdefault(gt.image_id, []).append(gt)
    matched: set[int] = set()

    tp_flags: list[bool] = []
    for pred in sorted(predictions, key=lambda p: p.confidence, reverse=True):
        best_iou, best_id = 0.0, None
        for gt in gt_by_image.get(pred.image_id, []):
            if id(gt) in matched:
                continue
            score = iou(pred.box, gt.box)
            if score > best_iou:
                best_iou, best_id = score, id(gt)
        if best_iou >= iou_threshold and best_id is not None:
            matched.add(best_id)
            tp_flags.append(True)
        else:
            tp_flags.append(False)

    num_gt, num_pred = len(ground_truths), len(predictions)
    tp = sum(tp_flags)
    return ClassMetrics(
        ap=_average_precision(tp_flags, num_gt),
        recall=tp / num_gt if num_gt else 0.0,
        precision=tp / num_pred if num_pred else 0.0,
        num_gt=num_gt,
        num_pred=num_pred,
    )


def evaluate(
    backend: str,
    predictions: list[Prediction],
    ground_truths: list[GroundTruth],
    latencies_s: list[float],
    iou_threshold: float = 0.5,
) -> BenchmarkResult:
    result = BenchmarkResult(backend=backend, latencies_s=latencies_s)
    for label in sorted({gt.label for gt in ground_truths}):
        result.per_class[label] = evaluate_class(
            [p for p in predictions if p.label == label],
            [gt for gt in ground_truths if gt.label == label],
            iou_threshold,
        )
    return result
