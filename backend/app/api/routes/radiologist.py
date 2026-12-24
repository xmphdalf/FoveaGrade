from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.ai.labels import DR_CLASSES
from app.api.deps import require_roles
from app.core import errors
from app.db.session import get_db
from app.models import Prediction, RadiologistReview, User
from app.models.entities import PredictionStatus, RoleName
from app.schemas.prediction import PredictionDetail, PredictionSummary, ReviewCreate
from app.services.predictions import to_detail, to_summary

router = APIRouter(prefix="/api/radiologist", tags=["radiologist"])
radiologist_only = require_roles(RoleName.RADIOLOGIST)


@router.get("/reviews", response_model=list[PredictionSummary])
def review_queue(
    status_filter: str = Query("pending", alias="status", pattern="^(pending|reviewed|all)$"),
    limit: int = Query(100, ge=1, le=500),
    user: User = Depends(radiologist_only),
    db: Session = Depends(get_db),
):
    """FR-24, FR-26. `pending` = not yet reviewed by me; `reviewed` = my review history."""
    mine = exists().where(
        RadiologistReview.prediction_id == Prediction.id,
        RadiologistReview.reviewer_id == user.id,
    )
    stmt = select(Prediction).where(Prediction.status == PredictionStatus.COMPLETED)
    if status_filter == "pending":
        stmt = stmt.where(~mine)
    elif status_filter == "reviewed":
        stmt = stmt.where(mine)
    stmt = stmt.order_by(Prediction.created_at.desc(), Prediction.id.desc()).limit(limit)
    return [to_summary(p, include_user=True) for p in db.scalars(stmt).all()]


@router.post("/reviews", response_model=PredictionDetail, status_code=status.HTTP_201_CREATED)
def submit_review(
    body: ReviewCreate, user: User = Depends(radiologist_only), db: Session = Depends(get_db)
):
    """FR-25, FR-28, FR-29. Stores quality verdict, final grade, reviewer and timestamp."""
    prediction = db.get(Prediction, body.prediction_id)
    if prediction is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, errors.NOT_FOUND)
    already = db.scalar(
        select(RadiologistReview).where(
            RadiologistReview.prediction_id == prediction.id,
            RadiologistReview.reviewer_id == user.id,
        )
    )
    if already is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already reviewed this result.")
    db.add(
        RadiologistReview(
            prediction_id=prediction.id,
            reviewer_id=user.id,
            image_quality=body.image_quality,
            agrees_with_ai=body.agrees_with_ai,
            final_class=body.final_class,
            final_label=DR_CLASSES[body.final_class] if body.final_class is not None else None,
            notes=body.notes,
        )
    )
    db.commit()
    db.refresh(prediction)
    return to_detail(prediction, include_user=True)
