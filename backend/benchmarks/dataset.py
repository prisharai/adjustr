"""COCO-format dataset loading and class mapping for the benchmark.

The benchmark is dataset-agnostic: point it at any COCO detection dataset of
property damage (see benchmarks/README.md for recommended public datasets).

Class handling per backend:
- **LocateAnything** is open-vocabulary: each dataset class name is turned
  into a natural-language query, so it is evaluated on the dataset's own
  classes directly.
- **YOLOv8 (COCO-pretrained)** is closed-set: its 80 COCO classes contain no
  damage concepts. Its predictions are mapped to dataset classes only where a
  name matches; everything else scores as a miss. This is the point of the
  comparison — the legacy system could not represent damage classes at all.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from benchmarks.metrics import GroundTruth


@dataclass
class CocoDataset:
    images: dict[str, Path]  # image_id -> file path
    ground_truths: list[GroundTruth]
    class_names: list[str]


def load_coco(annotations_file: Path, images_dir: Path, limit: int | None = None) -> CocoDataset:
    data = json.loads(annotations_file.read_text())
    categories = {c["id"]: c["name"].strip().lower() for c in data["categories"]}

    images: dict[str, Path] = {}
    for img in data["images"]:
        path = images_dir / img["file_name"]
        if path.exists():
            images[str(img["id"])] = path
    if limit is not None:
        images = dict(sorted(images.items())[:limit])

    ground_truths = []
    for ann in data["annotations"]:
        image_id = str(ann["image_id"])
        if image_id not in images:
            continue
        x, y, w, h = ann["bbox"]  # COCO bbox is xywh
        ground_truths.append(
            GroundTruth(
                image_id=image_id,
                label=categories[ann["category_id"]],
                box=(x, y, x + w, y + h),
            )
        )
    return CocoDataset(
        images=images,
        ground_truths=ground_truths,
        class_names=sorted(set(categories.values())),
    )


def queries_for_classes(class_names: list[str]) -> dict[str, str]:
    """Dataset class name -> natural-language grounding query."""
    return {name: name.replace("_", " ").replace("-", " ") for name in class_names}
