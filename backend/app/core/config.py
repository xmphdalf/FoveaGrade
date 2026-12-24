"""Application settings, read from environment variables (or a .env file).

Nothing secret is hard-coded here: copy `.env.example` to `.env` and fill it in.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR / ".env", BACKEND_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RetinaSense AI"
    environment: str = "development"

    # Database
    database_url: str = "postgresql+psycopg://retinasense:retinasense@localhost:5432/retinasense"

    # Auth
    # Required, at least 32 characters. Generate one with:
    #   python -c "import secrets; print(secrets.token_urlsafe(48))"
    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # CORS (comma-separated list of allowed frontend origins)
    cors_origins: str = "http://localhost:5173"

    # File storage
    storage_dir: Path = BACKEND_DIR / "storage"
    max_upload_mb: int = 10
    allowed_image_types: str = "image/jpeg,image/png"
    min_image_side_px: int = 224

    # AI pipeline: "stub" until a trained model exists, then "torch"
    ai_backend: str = "stub"
    model_weights_path: Path | None = None  # e.g. ../ml/models/run1/best.pt
    model_name: str = "efficientnet_b0"  # used only if model_card.json is missing
    model_version: str = "0.0.0"  # used only if model_card.json is missing
    model_device: str = "cpu"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def allowed_image_type_list(self) -> list[str]:
        return [t.strip() for t in self.allowed_image_types.split(",") if t.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def images_dir(self) -> Path:
        return self.storage_dir / "images"

    @property
    def explanations_dir(self) -> Path:
        return self.storage_dir / "explanations"


@lru_cache
def get_settings() -> Settings:
    return Settings()
