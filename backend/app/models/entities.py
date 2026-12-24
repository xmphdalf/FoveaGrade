from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RoleName:
    ADMIN = "admin"
    USER = "user"
    RADIOLOGIST = "radiologist"
    ALL = (ADMIN, USER, RADIOLOGIST)


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True)
    description: Mapped[str | None] = mapped_column(String(255))

    users: Mapped[list["User"]] = relationship(back_populates="role")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(255))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    role: Mapped[Role] = relationship(back_populates="users", lazy="joined")
    images: Mapped[list["FundusImage"]] = relationship(back_populates="owner")

    @property
    def role_name(self) -> str:
        return self.role.name


class RevokedToken(Base):
    """Access tokens invalidated by logout (FR-05). Rows can be purged after expires_at."""

    __tablename__ = "revoked_tokens"

    jti: Mapped[str] = mapped_column(String(64), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ModelVersion(Base):
    __tablename__ = "model_versions"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_model_name_version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    version: Mapped[str] = mapped_column(String(50))
    architecture: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    # JSON text with actual evaluation results once the model is trained (SRD 10.6).
    evaluation_metrics: Mapped[str | None] = mapped_column(Text)
    is_stub: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FundusImage(Base):
    __tablename__ = "fundus_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True)
    content_type: Mapped[str] = mapped_column(String(50))
    size_bytes: Mapped[int] = mapped_column(Integer)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    owner: Mapped[User] = relationship(back_populates="images")
    predictions: Mapped[list["Prediction"]] = relationship(back_populates="image")


class PredictionStatus:
    COMPLETED = "completed"
    FAILED = "failed"


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        CheckConstraint("predicted_class BETWEEN 0 AND 4", name="ck_prediction_class_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    image_id: Mapped[int] = mapped_column(
        ForeignKey("fundus_images.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    model_version_id: Mapped[int | None] = mapped_column(ForeignKey("model_versions.id"))
    status: Mapped[str] = mapped_column(String(20), default=PredictionStatus.COMPLETED)
    predicted_class: Mapped[int | None] = mapped_column(Integer)
    predicted_label: Mapped[str | None] = mapped_column(String(64))
    confidence: Mapped[float | None] = mapped_column(Float)
    inference_ms: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )

    image: Mapped[FundusImage] = relationship(back_populates="predictions", lazy="joined")
    user: Mapped[User] = relationship(lazy="joined")
    model_version: Mapped[ModelVersion | None] = relationship(lazy="joined")
    probabilities: Mapped[list["ClassProbability"]] = relationship(
        back_populates="prediction",
        cascade="all, delete-orphan",
        order_by="ClassProbability.class_index",
        lazy="selectin",
    )
    explanations: Mapped[list["Explanation"]] = relationship(
        back_populates="prediction", cascade="all, delete-orphan", lazy="selectin"
    )
    reviews: Mapped[list["RadiologistReview"]] = relationship(
        back_populates="prediction", cascade="all, delete-orphan", lazy="selectin"
    )


class ClassProbability(Base):
    __tablename__ = "class_probabilities"
    __table_args__ = (
        UniqueConstraint("prediction_id", "class_index", name="uq_probability_class"),
        CheckConstraint("class_index BETWEEN 0 AND 4", name="ck_probability_class_range"),
        CheckConstraint("probability >= 0 AND probability <= 1", name="ck_probability_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int] = mapped_column(ForeignKey("predictions.id", ondelete="CASCADE"))
    class_index: Mapped[int] = mapped_column(Integer)
    class_label: Mapped[str] = mapped_column(String(64))
    probability: Mapped[float] = mapped_column(Float)

    prediction: Mapped[Prediction] = relationship(back_populates="probabilities")


class Explanation(Base):
    """Grad-CAM output for a prediction (SRD 10.5, 12)."""

    __tablename__ = "explanations"

    id: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int] = mapped_column(
        ForeignKey("predictions.id", ondelete="CASCADE"), index=True
    )
    method: Mapped[str] = mapped_column(String(32), default="grad-cam")
    target_class: Mapped[int] = mapped_column(Integer)
    target_layer: Mapped[str | None] = mapped_column(String(100))
    heatmap_filename: Mapped[str | None] = mapped_column(String(255))
    overlay_filename: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    prediction: Mapped[Prediction] = relationship(back_populates="explanations")


class ImageQuality:
    ACCEPTABLE = "acceptable"
    POOR = "poor"
    UNGRADABLE = "ungradable"
    ALL = (ACCEPTABLE, POOR, UNGRADABLE)


class RadiologistReview(Base):
    __tablename__ = "radiologist_reviews"
    __table_args__ = (
        UniqueConstraint("prediction_id", "reviewer_id", name="uq_review_per_reviewer"),
        CheckConstraint(
            "final_class IS NULL OR final_class BETWEEN 0 AND 4", name="ck_review_class_range"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int] = mapped_column(
        ForeignKey("predictions.id", ondelete="CASCADE"), index=True
    )
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    image_quality: Mapped[str] = mapped_column(String(20))
    agrees_with_ai: Mapped[bool | None] = mapped_column(Boolean)
    final_class: Mapped[int | None] = mapped_column(Integer)
    final_label: Mapped[str | None] = mapped_column(String(64))
    notes: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    prediction: Mapped[Prediction] = relationship(back_populates="reviews")
    reviewer: Mapped[User] = relationship(lazy="joined")
