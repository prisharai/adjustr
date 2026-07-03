"""Detector abstraction shared by all inference backends."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence


@dataclass(frozen=True)
class BoundingBox:
    """Axis-aligned box in absolute pixel coordinates."""

    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def area(self) -> float:
        return max(0.0, self.x2 - self.x1) * max(0.0, self.y2 - self.y1)

    def normalized_area(self, image_width: int, image_height: int) -> float:
        denom = image_width * image_height
        return self.area / denom if denom else 0.0

    def as_dict(self) -> dict[str, float]:
        return {"x1": self.x1, "y1": self.y1, "x2": self.x2, "y2": self.y2}


@dataclass(frozen=True)
class RawDetection:
    """A single grounded detection, before assessment-level interpretation."""

    label: str  # the query/class the detection answers
    confidence: float
    box: BoundingBox
    image_width: int = 0
    image_height: int = 0
    metadata: dict = field(default_factory=dict)


class Detector(ABC):
    """Interface every inference backend implements.

    ``labels`` are open-vocabulary natural-language queries. Closed-set
    backends (e.g. YOLO) may ignore them and return their own class names.
    """

    name: str = "base"

    @abstractmethod
    def detect(self, image_path: Path, labels: Sequence[str]) -> list[RawDetection]:
        """Run inference on one image and return grounded detections."""

    def detect_batch(
        self, image_paths: Sequence[Path], labels: Sequence[str]
    ) -> dict[Path, list[RawDetection]]:
        """Run inference on several images. Backends may override to batch."""
        return {path: self.detect(path, labels) for path in image_paths}

    def warmup(self) -> None:
        """Optional: load weights eagerly (called at app startup)."""
