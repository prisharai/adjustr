"""API response schemas (pydantic v2)."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models import AssessmentStatus


class ImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_size: int


class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: AssessmentStatus
    created_at: datetime
    completed_at: datetime | None
    error: str | None
    requested_model: str | None
    processed_images: int
    images: list[ImageOut]
    report: dict | None


class AssessmentCreated(BaseModel):
    id: int
    status: AssessmentStatus
    image_count: int


class AssessmentListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: AssessmentStatus
    created_at: datetime
