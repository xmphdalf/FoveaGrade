"""Image validation and preprocessing (SRD 10.2, FR-09).

Validation runs before any AI work, so invalid uploads are rejected cheaply (SRD 14.2).
If experiments show that fundus-specific steps help (circular crop, CLAHE, Ben Graham
contrast normalisation), add them here AND in ml/retinasense_ml/transforms.py, then retrain.
"""

import io
from dataclasses import dataclass

import numpy as np
from PIL import Image, UnidentifiedImageError

# ImageNet statistics, matching torchvision's pretrained EfficientNet-B0 weights.
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
DEFAULT_INPUT_SIZE = 224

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


def preprocess(image: Image.Image, size: int = DEFAULT_INPUT_SIZE) -> np.ndarray:
    """Resize + normalise to a float32 array shaped (3, size, size), channels first."""
    resized = image.convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    array = np.asarray(resized, dtype=np.float32) / 255.0
    array = (array - IMAGENET_MEAN) / IMAGENET_STD
    return array.transpose(2, 0, 1).copy()
