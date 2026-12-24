from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProbabilityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    class_index: int
    class_label: str
    probability: float


class ExplanationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    method: str
    target_class: int
    target_layer: str | None
    heatmap_url: str | None = None
    overlay_url: str | None = None


class ModelVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    version: str
    architecture: str | None
    is_stub: bool
    evaluation_metrics: str | None = None


class ImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    original_filename: str
    content_type: str
    size_bytes: int
    width: int
    height: int
    uploaded_at: datetime
    url: str


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    prediction_id: int
    reviewer_id: int
    reviewer_name: str
    image_quality: str
    agrees_with_ai: bool | None
    final_class: int | None
    final_label: str | None
    notes: str | None
    reviewed_at: datetime


class PredictionSummary(BaseModel):
    id: int
    status: str
    predicted_class: int | None
    predicted_label: str | None
    confidence: float | None
    created_at: datetime
    image_filename: str
    is_stub: bool
    reviewed: bool
    user_id: int
    user_email: str | None = None


class PredictionDetail(PredictionSummary):
    inference_ms: float | None
    image: ImageOut
    probabilities: list[ProbabilityOut]
    explanations: list[ExplanationOut]
    model_version: ModelVersionOut | None
    reviews: list[ReviewOut]
    disclaimer: str = (
        "RetinaSense AI is an academic prototype and decision-support tool. "
        "It does not replace professional medical diagnosis."
    )


class ReviewCreate(BaseModel):
    prediction_id: int
    image_quality: str = Field(pattern="^(acceptable|poor|ungradable)$")
    agrees_with_ai: bool | None = None
    final_class: int | None = Field(default=None, ge=0, le=4)
    notes: str | None = Field(default=None, max_length=2000)


class AdminStats(BaseModel):
    total_users: int
    active_users: int
    users_by_role: dict[str, int]
    total_predictions: int
    predictions_last_7_days: int
    predictions_by_class: dict[str, int]
    reviewed_predictions: int
    pending_reviews: int
