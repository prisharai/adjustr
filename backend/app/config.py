"""Typed application settings, overridable via environment / .env."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AdjustR"
    debug: bool = False
    cors_origins: list[str] = ["http://localhost:3000"]

    # SQLite by default for zero-setup local runs; point at Postgres in prod.
    database_url: str = "sqlite:///./data/adjustr.db"

    # Uploads
    upload_dir: Path = Path("./data/uploads")
    max_file_size: int = 20 * 1024 * 1024  # per image
    max_images_per_assessment: int = 15
    allowed_extensions: frozenset[str] = frozenset({".jpg", ".jpeg", ".png", ".webp"})

    # Inference
    detector_backend: Literal["locate_anything", "yolov8", "stub"] = "locate_anything"
    locate_anything_model_id: str = "nvidia/LocateAnything-3B"
    device: str = "auto"  # auto | cuda | mps | cpu

    @property
    def sqlalchemy_connect_args(self) -> dict:
        if self.database_url.startswith("sqlite"):
            return {"check_same_thread": False}
        return {}


settings = Settings()
