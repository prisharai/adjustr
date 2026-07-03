from __future__ import annotations

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Assessment, PropertyImage
from app.schemas import AssessmentCreated, AssessmentListItem, AssessmentOut
from app.services import storage
from app.services.pipeline import AVAILABLE_MODELS, model_catalog, run_assessment

router = APIRouter(prefix="/api/assessments", tags=["assessments"])
models_router = APIRouter(prefix="/api/models", tags=["models"])


@models_router.get("")
def list_models() -> list[dict]:
    """Model availability for the frontend picker (incl. demo fallback)."""
    return model_catalog()


@router.post("", response_model=AssessmentCreated, status_code=status.HTTP_202_ACCEPTED)
async def create_assessment(
    files: list[UploadFile],
    background_tasks: BackgroundTasks,
    model: str = Form("locate_anything"),
    db: Session = Depends(get_db),
) -> AssessmentCreated:
    """Upload 1-N property images and queue a damage assessment."""
    if model not in AVAILABLE_MODELS:
        raise HTTPException(400, f"Unknown model {model!r}; choose from {AVAILABLE_MODELS}")
    if not files:
        raise HTTPException(400, "At least one image is required")
    if len(files) > settings.max_images_per_assessment:
        raise HTTPException(
            400, f"At most {settings.max_images_per_assessment} images per assessment"
        )

    assessment = Assessment(requested_model=model)
    db.add(assessment)
    db.flush()  # allocate id for the storage directory

    try:
        for file in files:
            filename, path, size = await storage.save_upload(file, assessment.id)
            db.add(
                PropertyImage(
                    assessment_id=assessment.id,
                    filename=filename,
                    stored_path=str(path),
                    file_size=size,
                )
            )
    except storage.InvalidUploadError as exc:
        db.rollback()
        storage.delete_assessment_files(assessment.id)
        raise HTTPException(422, str(exc)) from exc

    db.commit()
    background_tasks.add_task(run_assessment, assessment.id)
    return AssessmentCreated(
        id=assessment.id, status=assessment.status, image_count=len(files)
    )


@router.get("", response_model=list[AssessmentListItem])
def list_assessments(db: Session = Depends(get_db)) -> list[Assessment]:
    return list(
        db.scalars(select(Assessment).order_by(Assessment.created_at.desc()).limit(50))
    )


@router.get("/{assessment_id}", response_model=AssessmentOut)
def get_assessment(assessment_id: int, db: Session = Depends(get_db)) -> Assessment:
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise HTTPException(404, "Assessment not found")
    return assessment


@router.delete(
    "/{assessment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    # explicit: `from __future__ import annotations` turns `-> None` into a
    # truthy string that FastAPI would otherwise treat as a response model
    response_model=None,
)
def delete_assessment(assessment_id: int, db: Session = Depends(get_db)) -> None:
    assessment = db.get(Assessment, assessment_id)
    if assessment is None:
        raise HTTPException(404, "Assessment not found")
    db.delete(assessment)
    db.commit()
    storage.delete_assessment_files(assessment_id)
