from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core import errors
from app.db.session import get_db
from app.models import ModelVersion, Prediction, RadiologistReview, Role, User
from app.models.entities import RoleName
from app.schemas.auth import AdminCreateUser, UserOut, UserStatusUpdate
from app.schemas.prediction import AdminStats, ModelVersionOut, PredictionSummary
from app.services.predictions import to_summary
from app.services.users import create_user, email_taken

router = APIRouter(
    prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_roles(RoleName.ADMIN))]
)


@router.get("/users", response_model=list[UserOut])
def list_users(
    role: str | None = Query(None, pattern="^(admin|user|radiologist)$"),
    search: str | None = Query(None, max_length=100),
    db: Session = Depends(get_db),
):
    """List accounts, optionally filtered by role or search text."""
    stmt = select(User).join(User.role).order_by(User.created_at.desc())
    if role:
        stmt = stmt.where(Role.name == role)
    if search:
        like = f"%{search.lower()}%"
        stmt = stmt.where(func.lower(User.email).like(like) | func.lower(User.full_name).like(like))
    return [UserOut.model_validate(u) for u in db.scalars(stmt).unique().all()]


@router.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def admin_create_user(body: AdminCreateUser, db: Session = Depends(get_db)):
    """Admins create radiologist (and other admin) accounts."""
    if email_taken(db, body.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    user = create_user(
        db,
        email=body.email,
        full_name=body.full_name,
        password=body.password,
        phone=body.phone,
        role=body.role,
    )
    return UserOut.model_validate(user)


@router.patch("/users/{user_id}/status", response_model=UserOut)
def set_user_status(
    user_id: int,
    body: UserStatusUpdate,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    """Activate or deactivate an account."""
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, errors.NOT_FOUND)
    if user.id == admin.id and not body.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate your own account.")
    user.is_active = body.is_active
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/predictions", response_model=list[PredictionSummary])
def monitor_predictions(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """All analyses, newest first, with the uploader's email."""
    rows = db.scalars(
        select(Prediction)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [to_summary(p, include_user=True) for p in rows]


@router.get("/stats", response_model=AdminStats)
def stats(db: Session = Depends(get_db)):
    """Counts for the admin dashboard."""
    by_role = dict(
        db.execute(select(Role.name, func.count(User.id)).join(User.role).group_by(Role.name)).all()
    )
    by_class = dict(
        db.execute(
            select(Prediction.predicted_label, func.count(Prediction.id))
            .where(Prediction.predicted_label.is_not(None))
            .group_by(Prediction.predicted_label)
        ).all()
    )
    total_predictions = db.scalar(select(func.count(Prediction.id))) or 0
    reviewed = db.scalar(select(func.count(func.distinct(RadiologistReview.prediction_id)))) or 0
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    return AdminStats(
        total_users=db.scalar(select(func.count(User.id))) or 0,
        active_users=db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0,
        users_by_role={r: by_role.get(r, 0) for r in RoleName.ALL},
        total_predictions=total_predictions,
        predictions_last_7_days=db.scalar(
            select(func.count(Prediction.id)).where(Prediction.created_at >= week_ago)
        )
        or 0,
        predictions_by_class=by_class,
        reviewed_predictions=reviewed,
        pending_reviews=total_predictions - reviewed,
    )


@router.get("/models", response_model=list[ModelVersionOut])
def model_versions(db: Session = Depends(get_db)):
    """Model versions and their recorded evaluation results."""
    return db.scalars(select(ModelVersion).order_by(ModelVersion.created_at.desc())).all()
