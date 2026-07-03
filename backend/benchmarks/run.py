"""Benchmark runner: LocateAnything-3B vs legacy YOLOv8 on a COCO dataset.

Usage:
    python -m benchmarks.run --annotations path/to/_annotations.coco.json \
        --images path/to/images --backends locate_anything yolov8 stub \
        --limit 100 --out benchmarks/results

Produces ``results.json`` plus charts and a markdown summary table.
"""
from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

from benchmarks.dataset import load_coco, queries_for_classes
from benchmarks.metrics import BenchmarkResult, Prediction, evaluate
from ml.detectors import create_detector

logger = logging.getLogger("benchmarks")


def run_backend(
    backend: str, dataset, iou_threshold: float, device: str
) -> BenchmarkResult:
    kwargs: dict = {"device": device} if backend == "locate_anything" else {}
    detector = create_detector(backend, **kwargs)
    detector.warmup()

    query_map = queries_for_classes(dataset.class_names)  # class -> query
    label_map = {q.lower(): c for c, q in query_map.items()}  # answers -> class

    predictions: list[Prediction] = []
    latencies: list[float] = []
    for i, (image_id, path) in enumerate(dataset.images.items()):
        start = time.perf_counter()
        detections = detector.detect(path, list(query_map.values()))
        latencies.append(time.perf_counter() - start)
        for det in detections:
            # Map the detector's label back to a dataset class. Closed-set
            # backends (YOLO) return their own class names; anything that
            # doesn't correspond to a dataset class counts as a false
            # positive only if it collides with a class name, else dropped.
            label = label_map.get(det.label.lower(), det.label.lower())
            predictions.append(
                Prediction(
                    image_id=image_id,
                    label=label,
                    confidence=det.confidence,
                    box=(det.box.x1, det.box.y1, det.box.x2, det.box.y2),
                )
            )
        if (i + 1) % 10 == 0:
            logger.info("%s: %d/%d images", backend, i + 1, len(dataset.images))

    return evaluate(backend, predictions, dataset.ground_truths, latencies, iou_threshold)


def summarize(results: list[BenchmarkResult]) -> str:
    lines = [
        "| Backend | mAP@0.5 | Mean recall | Mean latency (s/img) | Images/s |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        ips = 1 / r.mean_latency_s if r.mean_latency_s else 0.0
        lines.append(
            f"| {r.backend} | {r.map50:.3f} | {r.mean_recall:.3f} "
            f"| {r.mean_latency_s:.2f} | {ips:.2f} |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", type=Path, required=True)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument(
        "--backends", nargs="+", default=["locate_anything", "yolov8"],
        choices=["locate_anything", "yolov8", "stub"],
    )
    parser.add_argument("--limit", type=int, default=None, help="cap image count")
    parser.add_argument("--iou", type=float, default=0.5)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--out", type=Path, default=Path("benchmarks/results"))
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    dataset = load_coco(args.annotations, args.images, args.limit)
    logger.info(
        "Loaded %d images, %d boxes, classes: %s",
        len(dataset.images), len(dataset.ground_truths), dataset.class_names,
    )

    results = [
        run_backend(backend, dataset, args.iou, args.device)
        for backend in args.backends
    ]

    args.out.mkdir(parents=True, exist_ok=True)
    payload = {
        r.backend: {
            "map50": r.map50,
            "mean_recall": r.mean_recall,
            "mean_latency_s": r.mean_latency_s,
            "per_class": {
                name: {"ap": m.ap, "recall": m.recall, "precision": m.precision,
                       "num_gt": m.num_gt, "num_pred": m.num_pred}
                for name, m in r.per_class.items()
            },
        }
        for r in results
    }
    (args.out / "results.json").write_text(json.dumps(payload, indent=2))

    table = summarize(results)
    (args.out / "summary.md").write_text(f"# Benchmark summary\n\n{table}\n")
    print(table)

    try:
        from benchmarks.plot import plot_results

        plot_results(results, args.out)
        logger.info("Charts written to %s", args.out)
    except ImportError:
        logger.warning("matplotlib not installed; skipping charts")


if __name__ == "__main__":
    main()
