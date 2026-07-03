"""Deterministic stub backend for tests and GPU-less demos.

Two behaviors:
- **Curated demo images** (shipped in ``frontend/public/demo``, identified by
  content hash in ``demo_manifest.json``) return hand-verified detections, so
  the built-in demo produces correct results on any machine.
- **Any other image** returns deterministic pseudo-detections derived from the
  file hash — placeholder output that exercises the pipeline, NOT real
  analysis. The report is labeled with the backend name so the UI can warn.
"""
from __future__ import annotations

import hashlib
import json
from functools import cached_property
from pathlib import Path
from typing import Sequence

from PIL import Image

from ml.detectors.base import BoundingBox, Detector, RawDetection

_MANIFEST_PATH = Path(__file__).with_name("demo_manifest.json")


class StubDetector(Detector):
    name = "stub"

    @cached_property
    def _manifest(self) -> dict:
        try:
            return json.loads(_MANIFEST_PATH.read_text())
        except (OSError, json.JSONDecodeError):
            return {}

    def detect(self, image_path: Path, labels: Sequence[str]) -> list[RawDetection]:
        with Image.open(image_path) as img:
            width, height = img.size
        contents = image_path.read_bytes()
        curated = self._manifest.get(hashlib.sha256(contents).hexdigest())
        if curated is not None:
            return self._from_manifest(curated, width, height)
        return self._pseudo_random(hashlib.sha256(contents).digest(), labels, width, height)

    def _from_manifest(self, entry: dict, width: int, height: int) -> list[RawDetection]:
        from ml.assessment.taxonomy import BY_SLUG

        detections = []
        for det in entry["detections"]:
            damage_type = BY_SLUG.get(det["slug"])
            if damage_type is None:
                continue
            fx1, fy1, fx2, fy2 = det["box"]
            detections.append(
                RawDetection(
                    label=damage_type.query,
                    confidence=det["confidence"],
                    box=BoundingBox(fx1 * width, fy1 * height, fx2 * width, fy2 * height),
                    image_width=width,
                    image_height=height,
                    metadata={
                        "model": "stub-curated",
                        "source": entry["source"],
                        "severity": det.get("severity"),
                    },
                )
            )
        return detections

    @staticmethod
    def _pseudo_random(
        digest: bytes, labels: Sequence[str], width: int, height: int
    ) -> list[RawDetection]:
        detections: list[RawDetection] = []
        count = 1 + digest[0] % 3
        for i in range(count):
            label = labels[digest[i + 1] % len(labels)]
            cx, cy = digest[i + 2] / 255, digest[i + 3] / 255
            w, h = 0.15 + 0.2 * (digest[i + 4] / 255), 0.15 + 0.2 * (digest[i + 5] / 255)
            detections.append(
                RawDetection(
                    label=label,
                    confidence=0.5 + 0.45 * (digest[i + 6] / 255),
                    box=BoundingBox(
                        x1=max(0.0, (cx - w / 2)) * width,
                        y1=max(0.0, (cy - h / 2)) * height,
                        x2=min(1.0, (cx + w / 2)) * width,
                        y2=min(1.0, (cy + h / 2)) * height,
                    ),
                    image_width=width,
                    image_height=height,
                    metadata={"model": "stub"},
                )
            )
        return detections
