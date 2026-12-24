"""Image validation and preprocessing.

Validation runs before any AI work, so invalid uploads are rejected cheaply.
Preparation must match ml/retinasense_ml/transforms.py. To add another fundus-specific step
(CLAHE, Ben Graham contrast normalisation), change both files, then retrain.
"""

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image, UnidentifiedImageError

# ImageNet statistics, matching torchvision's pretrained EfficientNet weights.
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
DEFAULT_INPUT_SIZE = 224

# Border cropping settings, identical to ml/retinasense_ml/config.py.
BORDER_THRESHOLD = 15
BORDER_MIN_SHARE = 0.02

FORMAT_TO_MIME = {"JPEG": "image/jpeg", "PNG": "image/png"}


class ImageValidationError(ValueError):
    """Raised with a user-facing message when an upload is not acceptable."""


@dataclass
class ValidatedImage:
    image: Image.Image  # RGB
    mime_type: str
    width: int
    height: int


def validate_image_bytes(
    data: bytes,
    *,
    allowed_mime_types: list[str],
    max_bytes: int,
    min_side_px: int,
) -> ValidatedImage:
    from app.core import errors

    if not data:
        raise ImageValidationError(errors.INVALID_IMAGE)
    if len(data) > max_bytes:
        raise ImageValidationError(errors.FILE_TOO_LARGE)
    try:
        with Image.open(io.BytesIO(data)) as probe:
            probe.verify()  # detects truncated / corrupt files
        image = Image.open(io.BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ImageValidationError(errors.INVALID_IMAGE) from None

    mime = FORMAT_TO_MIME.get(image.format or "")
    if mime is None or mime not in allowed_mime_types:
        raise ImageValidationError(errors.UNSUPPORTED_FILE)

    width, height = image.size
    if min(width, height) < min_side_px:
        raise ImageValidationError(errors.INVALID_IMAGE)

    return ValidatedImage(image=image.convert("RGB"), mime_type=mime, width=width, height=height)


def border_box(image: Image.Image) -> tuple[int, int, int, int]:
    """Box (left, top, right, bottom) around the retina, without the black border.

    Returns the full image when no sensible box is found (for example a very dark photo).
    """
    width, height = image.size
    bright = np.asarray(image.convert("RGB")).max(axis=2) > BORDER_THRESHOLD
    rows = np.flatnonzero(bright.mean(axis=1) > BORDER_MIN_SHARE)
    cols = np.flatnonzero(bright.mean(axis=0) > BORDER_MIN_SHARE)
    if len(rows) == 0 or len(cols) == 0:
        return 0, 0, width, height
    left, top, right, bottom = int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1
    if right - left < width / 4 or bottom - top < height / 4:
        return 0, 0, width, height
    return left, top, right, bottom


def preprocess(
    image: Image.Image, size: int = DEFAULT_INPUT_SIZE, crop: bool = False
) -> np.ndarray:
    """Crop, resize and normalise to a float32 array shaped (3, size, size), channels first."""
    image = image.convert("RGB")
    if crop:
        image = image.crop(border_box(image))
    resized = image.resize((size, size), Image.Resampling.BILINEAR)
    array = np.asarray(resized, dtype=np.float32) / 255.0
    array = (array - IMAGENET_MEAN) / IMAGENET_STD
    return array.transpose(2, 0, 1).copy()
