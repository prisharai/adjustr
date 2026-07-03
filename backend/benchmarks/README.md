# Benchmark: LocateAnything-3B vs. YOLOv8

Compares the current detector (NVIDIA LocateAnything-3B, open-vocabulary
grounding) against the legacy detector (YOLOv8n pretrained on COCO) on a
property-damage detection dataset.

## Why this comparison is the point

The legacy system ran a **closed-set COCO detector** and heuristically mapped
generic object classes ("bench", "umbrella", ...) onto damage types. It cannot
represent damage concepts at all, so on a damage-annotated dataset it scores
near-zero recall — this benchmark quantifies that gap rather than assuming it.
LocateAnything is queried with each dataset class as a natural-language
description, which is exactly how the production pipeline queries it with the
damage taxonomy.

## Metrics

- **AP@0.5 / mAP@0.5** — 101-point interpolated average precision per class,
  averaged (COCO protocol, IoU ≥ 0.5 greedy matching)
- **Mean recall / precision** at IoU 0.5
- **Latency** — mean seconds per image, single-stream

## Dataset

Any COCO-format detection dataset works. Recommended public options (both on
Roboflow Universe, exportable as *COCO JSON*):

- *Wall damage / crack detection* datasets (classes: crack, water damage, mold)
- *Roof damage* datasets (classes: hail, missing shingles, wind damage)

Place the export anywhere and point the runner at it.

## Run

```bash
cd backend
source .venv/bin/activate
python -m benchmarks.run \
  --annotations /path/to/_annotations.coco.json \
  --images /path/to/images \
  --backends locate_anything yolov8 \
  --limit 200 \
  --out benchmarks/results
```

Outputs in `--out`: `results.json` (full per-class metrics), `summary.md`
(markdown table), `benchmark_summary.png` and `benchmark_per_class.png`.

## Hardware notes

LocateAnything-3B requires an NVIDIA GPU for realistic throughput (bfloat16,
~7 GB VRAM). On non-CUDA machines the runner still works for the `yolov8` and
`stub` backends; run the `locate_anything` arm on a GPU host (Colab/T4 is
sufficient) with the same command.
