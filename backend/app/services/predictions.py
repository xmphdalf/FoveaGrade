from app.models import Prediction, User
from app.models.entities import RoleName
from app.schemas.prediction import (
    ExplanationOut,
    ImageOut,
    ModelVersionOut,
    PredictionDetail,
    PredictionSummary,
    ProbabilityOut,
    ReviewOut,
)


def can_view(user: User, prediction: Prediction) -> bool:
    """Owners see their own records; admins and radiologists see all (SRD 14.3, 18)."""
    return prediction.user_id == user.id or user.role_name in (
        RoleName.ADMIN,
        RoleName.RADIOLOGIST,
    )


def to_summary(p: Prediction, include_user: bool = False) -> PredictionSummary:
    return PredictionSummary(
        id=p.id,
        status=p.status,
        predicted_class=p.predicted_class,
        predicted_label=p.predicted_label,
        confidence=p.confidence,
        created_at=p.created_at,
        image_filename=p.image.original_filename,
        is_stub=bool(p.model_version and p.model_version.is_stub),
        reviewed=bool(p.reviews),
        user_id=p.user_id,
        user_email=p.user.email if include_user else None,
    )


def to_detail(p: Prediction, include_user: bool = False) -> PredictionDetail:
    summary = to_summary(p, include_user)
    base = f"/api/predictions/{p.id}"
    return PredictionDetail(
        **summary.model_dump(),
        inference_ms=p.inference_ms,
        image=ImageOut(
            id=p.image.id,
            original_filename=p.image.original_filename,
            content_type=p.image.content_type,
            size_bytes=p.image.size_bytes,
            width=p.image.width,
            height=p.image.height,
            uploaded_at=p.image.uploaded_at,
            url=f"{base}/image",
        ),
        probabilities=[ProbabilityOut.model_validate(cp) for cp in p.probabilities],
        explanations=[
            ExplanationOut(
                id=e.id,
                method=e.method,
                target_class=e.target_class,
                target_layer=e.target_layer,
                heatmap_url=f"{base}/explanations/{e.id}/heatmap" if e.heatmap_filename else None,
                overlay_url=f"{base}/explanations/{e.id}/overlay" if e.overlay_filename else None,
            )
            for e in p.explanations
        ],
        model_version=ModelVersionOut.model_validate(p.model_version) if p.model_version else None,
        reviews=[
            ReviewOut(
                id=r.id,
                prediction_id=r.prediction_id,
                reviewer_id=r.reviewer_id,
                reviewer_name=r.reviewer.full_name,
                image_quality=r.image_quality,
                agrees_with_ai=r.agrees_with_ai,
                final_class=r.final_class,
                final_label=r.final_label,
                notes=r.notes,
                reviewed_at=r.reviewed_at,
            )
            for r in p.reviews
        ],
    )
