"""Controlled file storage for fundus images and Grad-CAM outputs (SRD 12).

Files live outside any public web root and are only served through authenticated API
routes. Server-side names are random UUIDs, so users' files never overwrite each other.
"""

import uuid
from pathlib import Path

from app.core.config import get_settings

EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png"}


def ensure_dirs() -> None:
    s = get_settings()
    s.images_dir.mkdir(parents=True, exist_ok=True)
    s.explanations_dir.mkdir(parents=True, exist_ok=True)


def save_image(data: bytes, mime_type: str, owner_id: int) -> str:
    ensure_dirs()
    name = f"u{owner_id}_{uuid.uuid4().hex}{EXTENSIONS[mime_type]}"
    (get_settings().images_dir / name).write_bytes(data)
    return name


def save_explanation(image, owner_id: int, kind: str) -> str:
    """Save a Grad-CAM PNG (kind = heatmap or overlay) and return its server-side name."""
    ensure_dirs()
    name = f"u{owner_id}_{uuid.uuid4().hex}_{kind}.png"
    image.save(get_settings().explanations_dir / name, format="PNG")
    return name


def delete_explanation(filename: str) -> None:
    explanation_path(filename).unlink(missing_ok=True)


def image_path(stored_filename: str) -> Path:
    return _safe_join(get_settings().images_dir, stored_filename)


def explanation_path(filename: str) -> Path:
    return _safe_join(get_settings().explanations_dir, filename)


def delete_image(stored_filename: str) -> None:
    image_path(stored_filename).unlink(missing_ok=True)


def _safe_join(base: Path, name: str) -> Path:
    path = (base / name).resolve()
    if base.resolve() not in path.parents:
        raise ValueError("Invalid file name")
    return path
