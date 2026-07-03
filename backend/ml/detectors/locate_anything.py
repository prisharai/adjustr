"""NVIDIA LocateAnything-3B backend.

LocateAnything is a vision-language grounding model: it takes an image plus a
natural-language description and returns bounding boxes as
``<box><x1><y1><x2><y2></box>`` tokens with coordinates normalized to
[0, 1000]. We query it with damage-specific descriptions from the taxonomy,
which is what lets the system detect *damage* directly instead of mapping
generic COCO classes onto damage heuristically (the old YOLOv8 approach).

Reference: https://huggingface.co/nvidia/LocateAnything-3B
"""
from __future__ import annotations

import logging
import re
from functools import cached_property
from pathlib import Path
from typing import Sequence

from PIL import Image

from ml.detectors.base import BoundingBox, Detector, RawDetection

logger = logging.getLogger(__name__)

_PROMPT_TEMPLATE = (
    "Locate all the instances that matches the following description: {query}."
)
# Boxes are emitted as <box><x1><y1><x2><y2></box>, coords in [0, 1000].
_BOX_RE = re.compile(r"<box><(\d+)><(\d+)><(\d+)><(\d+)></box>")


def resolve_device(preference: str = "auto") -> str:
    import torch

    if preference != "auto":
        return preference
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class LocateAnythingDetector(Detector):
    """Open-vocabulary damage grounding via nvidia/LocateAnything-3B."""

    name = "locate_anything"

    def __init__(
        self,
        model_id: str = "nvidia/LocateAnything-3B",
        device: str = "auto",
        generation_mode: str = "hybrid",
        max_new_tokens: int = 8192,
        default_confidence: float = 0.8,
    ) -> None:
        self.model_id = model_id
        self.device = resolve_device(device)
        self.generation_mode = generation_mode
        self.max_new_tokens = max_new_tokens
        # The parallel decoder does not expose per-box scores in text output;
        # boxes it commits to are high-precision, so we assign a fixed prior
        # and let the assessment layer weigh area/frequency instead.
        self.default_confidence = default_confidence

    @cached_property
    def _bundle(self):
        """Lazily load tokenizer/processor/model on first use."""
        import torch
        from transformers import AutoModel, AutoProcessor, AutoTokenizer

        logger.info("Loading %s on %s", self.model_id, self.device)
        dtype = torch.bfloat16 if self.device == "cuda" else torch.float32
        tokenizer = AutoTokenizer.from_pretrained(self.model_id, trust_remote_code=True)
        processor = AutoProcessor.from_pretrained(self.model_id, trust_remote_code=True)
        model = AutoModel.from_pretrained(
            self.model_id, torch_dtype=dtype, trust_remote_code=True
        ).to(self.device)
        model.eval()
        logger.info("LocateAnything loaded (dtype=%s)", dtype)
        return tokenizer, processor, model

    def warmup(self) -> None:
        _ = self._bundle

    def detect(self, image_path: Path, labels: Sequence[str]) -> list[RawDetection]:
        import torch

        tokenizer, processor, model = self._bundle
        image = Image.open(image_path).convert("RGB")
        width, height = image.size

        detections: list[RawDetection] = []
        for query in labels:
            prompt = _PROMPT_TEMPLATE.format(query=query)
            inputs = processor(images=image, text=prompt, return_tensors="pt").to(
                self.device
            )
            with torch.inference_mode():
                output_ids = model.generate(
                    **inputs,
                    max_new_tokens=self.max_new_tokens,
                    generation_mode=self.generation_mode,
                )
            text = tokenizer.decode(output_ids[0], skip_special_tokens=False)
            for box in self._parse_boxes(text, width, height):
                detections.append(
                    RawDetection(
                        label=query,
                        confidence=self.default_confidence,
                        box=box,
                        image_width=width,
                        image_height=height,
                        metadata={"model": self.model_id},
                    )
                )
        logger.info("%s: %d detections in %s", self.name, len(detections), image_path.name)
        return detections

    @staticmethod
    def _parse_boxes(text: str, width: int, height: int) -> list[BoundingBox]:
        boxes = []
        for match in _BOX_RE.finditer(text):
            x1, y1, x2, y2 = (int(v) for v in match.groups())
            boxes.append(
                BoundingBox(
                    x1=x1 / 1000 * width,
                    y1=y1 / 1000 * height,
                    x2=x2 / 1000 * width,
                    y2=y2 / 1000 * height,
                )
            )
        return boxes
