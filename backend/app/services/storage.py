"""Local-disk image storage with upload validation.

Files are stored under ``{upload_dir}/{assessment_id}/`` with sanitized,
collision-proofed names. Content is validated by actually decoding the image
(magic-byte + structure check via Pillow), not just by extension.
"""
from __future__ import annotations

import io
import re
import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.config import settings


class InvalidUploadError(ValueError):
    """Raised when an uploaded file fails validation."""


_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _sanitize(filename: str) -> str:
    name = Path(filename or "image").name
    return _SAFE_NAME_RE.sub("_", name)[:100] or "image"


async def save_upload(file: UploadFile, assessment_id: int) -> tuple[str, Path, int]:
    """Validate and persist one upload. Returns (original name, path, size)."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in settings.allowed_extensions:
        raise InvalidUploadError(
            f"Unsupported file type {suffix or '(none)'}; "
            f"allowed: {', '.join(sorted(settings.allowed_extensions))}"
        )

    contents = await file.read()
    if len(contents) > settings.max_file_size:
        raise InvalidUploadError(
            f"{file.filename} exceeds {settings.max_file_size // (1024 * 1024)} MB limit"
        )
    try:
        with Image.open(io.BytesIO(contents)) as img:
            img.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise InvalidUploadError(f"{file.filename} is not a valid image") from exc

    directory = settings.upload_dir / str(assessment_id)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{uuid.uuid4().hex[:8]}_{_sanitize(file.filename or 'image')}"
    path.write_bytes(contents)
    return file.filename or path.name, path, len(contents)


def delete_assessment_files(assessment_id: int) -> None:
    shutil.rmtree(settings.upload_dir / str(assessment_id), ignore_errors=True)
