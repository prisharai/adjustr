from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import assessments

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _apply_light_migrations()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    yield


def _apply_light_migrations() -> None:
    """create_all doesn't alter existing tables; add columns introduced after
    the initial schema so local SQLite databases keep working."""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "assessments" not in inspector.get_table_names():
        return
    columns = {c["name"] for c in inspector.get_columns("assessments")}
    added = {
        "requested_model": "VARCHAR(50)",
        "processed_images": "INTEGER DEFAULT 0",
    }
    for name, ddl in added.items():
        if name not in columns:
            with engine.begin() as conn:
                conn.execute(text(f"ALTER TABLE assessments ADD COLUMN {name} {ddl}"))


app = FastAPI(
    title=settings.app_name,
    description="AI property damage assessment: multi-image upload, "
    "open-vocabulary damage grounding (NVIDIA LocateAnything-3B), and "
    "structured adjuster-style reports.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_origin_regex,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(assessments.router)
app.include_router(assessments.models_router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok", "detector_backend": settings.detector_backend}
