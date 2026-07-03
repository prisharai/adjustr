"""Deterministic stub backend for tests and GPU-less demos."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Sequence

from PIL import Image

from ml.detectors.base import BoundingBox, Detector, RawDetection


class StubDetector(Detector):
    """Returns deterministic pseudo-detections derived from the file hash.

    Lets the full upload → assessment pipeline run end-to-end (CI, local dev
    without a GPU) with stable, reproducible output.
    """

    name = "stub"

    def detect(self, image_path: Path, labels: Sequence[str]) -> list[RawDetection]:
        with Image.open(image_path) as img:
            width, height = img.size
        digest = hashlib.sha256(image_path.read_bytes()).digest()
        detections: list[RawDetection] = []
        # Emit 1-3 detections, choosing labels deterministically from the hash.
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
