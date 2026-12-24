import json
import logging
import time

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.gradcam import GradCAMExplainer
from app.ai.inference import get_predictor
from app.ai.labels import DR_CLASSES
from app.ai.preprocessing import (
    DEFAULT_INPUT_SIZE,
    ImageValidationError,
    preprocess,
    validate_image_bytes,
)
from app.api.deps import get_current_user, require_roles
from app.core import errors
from app.core.config import get_settings
from app.db.session import get_db
from app.models import ClassProbability, Explanation, FundusImage, ModelVersion, Prediction, User
from app.models.entities import PredictionStatus, RoleName
from app.schemas.prediction import PredictionDetail, PredictionSummary
from app.services import storage
from app.services.predictions import can_view, to_detail, to_summary

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/predictions", tags=["predictions"])


def _model_version_row(db: Session, predictor) -> ModelVersion:
    metrics = json.dumps(predictor.evaluation_metrics) if predictor.evaluation_metrics else None
    row = db.scalar(
        select(ModelVersion).where(
            ModelVersion.name == predictor.model_name,
            ModelVersion.version == predictor.model_version,
        )
    )
    if row is None:
        row = ModelVersion(
            name=predictor.model_name,
            version=predictor.model_version,
            architecture=predictor.architecture,
            description="Placeholder: outputs are not real predictions."
            if predictor.is_stub
            else None,
            evaluation_metrics=metrics,
            is_stub=predictor.is_stub,
        )
        db.add(row)
        db.flush()
    elif metrics and row.evaluation_metrics != metrics:
        row.evaluation_metrics = metrics  # model re-evaluated since the row was created
    return row


@router.post("", response_model=PredictionDetail, status_code=status.HTTP_201_CREATED)
def create_prediction(
    file: UploadFile = File(...),
    user: User = Depends(require_roles(RoleName.USER)),
    db: Session = Depends(get_db),
):
    """Validate -> store -> preprocess -> predict -> Grad-CAM -> save.

    A plain `def` endpoint, so FastAPI runs the model in a worker thread and the server
    stays responsive while an image is being analysed.
    """
    settings = get_settings()
    if file.content_type not in settings.allowed_image_type_list:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, errors.UNSUPPORTED_FILE)
    data = file.file.read(settings.max_upload_bytes + 1)
    try:
        validated = validate_image_bytes(
            data,
            allowed_mime_types=settings.allowed_image_type_list,
            max_bytes=settings.max_upload_bytes,
            min_side_px=settings.min_image_side_px,
        )
    except ImageValidationError as exc:
        code = {
            errors.FILE_TOO_LARGE: 413,
            errors.UNSUPPORTED_FILE: status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        }.get(str(exc), 422)
        raise HTTPException(code, str(exc)) from None

    stored_name = storage.save_image(data, validated.mime_type, user.id)
    saved_explanations: list[str] = []
    try:
        image = FundusImage(
            owner_id=user.id,
            original_filename=(file.filename or "image")[:255],
            stored_filename=stored_name,
            content_type=validated.mime_type,
            size_bytes=len(data),
            width=validated.width,
            height=validated.height,
        )
        db.add(image)
        db.flush()

        predictor = get_predictor()
        started = time.perf_counter()
        tensor = preprocess(
            validated.image,
            size=getattr(predictor, "input_size", DEFAULT_INPUT_SIZE),
            crop=getattr(predictor, "crop_border", False),
        )
        output = predictor.predict(tensor)
        elapsed_ms = (time.perf_counter() - started) * 1000

        prediction = Prediction(
            image=image,
            user_id=user.id,
            model_version=_model_version_row(db, predictor),
            status=PredictionStatus.COMPLETED,
            predicted_class=output.predicted_class,
            predicted_label=output.predicted_label,
            confidence=output.confidence,
            inference_ms=round(elapsed_ms, 2),
            probabilities=[
                ClassProbability(class_index=i, class_label=DR_CLASSES[i], probability=p)
                for i, p in enumerate(output.probabilities)
            ],
        )
        db.add(prediction)

        # Grad-CAM for the predicted class. The stub has no network, so it returns None.
        cam = GradCAMExplainer(predictor).explain(tensor, validated.image, output.predicted_class)
        if cam is not None:
            heatmap_name = storage.save_explanation(cam.heatmap, user.id, "heatmap")
            saved_explanations.append(heatmap_name)
            overlay_name = storage.save_explanation(cam.overlay, user.id, "overlay")
            saved_explanations.append(overlay_name)
            prediction.explanations.append(
                Explanation(
                    method="grad-cam",
                    target_class=cam.target_class,
                    target_layer=cam.target_layer,
                    heatmap_filename=heatmap_name,
                    overlay_filename=overlay_name,
                )
            )

        db.commit()
    except Exception:
        db.rollback()
        storage.delete_image(stored_name)
        for name in saved_explanations:
            storage.delete_explanation(name)
        log.exception("Prediction failed")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, errors.AI_FAILURE) from None

    db.refresh(prediction)
    return to_detail(prediction)


@router.get("", response_model=list[PredictionSummary])
def list_my_predictions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The caller's own history only."""
    rows = db.scalars(
        select(Prediction)
        .where(Prediction.user_id == user.id)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [to_summary(p) for p in rows]


def _get_visible(db: Session, prediction_id: int, user: User) -> Prediction:
    p = db.get(Prediction, prediction_id)
    if p is None or not can_view(user, p):
        # 404 for both, so users cannot probe which ids exist.
        raise HTTPException(status.HTTP_404_NOT_FOUND, errors.NOT_FOUND)
    return p


@router.get("/{prediction_id}", response_model=PredictionDetail)
def get_prediction(
    prediction_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """One analysis with its probabilities, Grad-CAM and reviews."""
    p = _get_visible(db, prediction_id, user)
    return to_detail(p, include_user=user.role_name != RoleName.USER)


@router.get("/{prediction_id}/image")
def get_prediction_image(
    prediction_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    p = _get_visible(db, prediction_id, user)
    path = storage.image_path(p.image.stored_filename)
    if not path.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "The image file is no longer available.")
    return FileResponse(path, media_type=p.image.content_type)


@router.get("/{prediction_id}/explanations/{explanation_id}/{kind}")
def get_explanation_image(
    prediction_id: int,
    explanation_id: int,
    kind: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = _get_visible(db, prediction_id, user)
    exp = next((e for e in p.explanations if e.id == explanation_id), None)
    filename = None
    if exp is not None:
        filename = {"heatmap": exp.heatmap_filename, "overlay": exp.overlay_filename}.get(kind)
    if not filename or not storage.explanation_path(filename).exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "The visualization is not available.")
    return FileResponse(storage.explanation_path(filename), media_type="image/png")
