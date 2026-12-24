"""Image transforms.

`eval_transform` must match backend/app/ai/preprocessing.preprocess (crop the black border,
resize to a square with bilinear filtering, scale to 0-1, ImageNet normalisation).
Augmentation is only used in training.
"""

import numpy as np
from PIL import Image
from torchvision import transforms as T

from retinasense_ml.config import (
    BORDER_MIN_SHARE,
    BORDER_THRESHOLD,
    IMAGENET_MEAN,
    IMAGENET_STD,
    INPUT_SIZE,
)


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


def crop_border(image: Image.Image) -> Image.Image:
    return image.crop(border_box(image))


def _prepare(size: int, crop: bool) -> list:
    steps = [T.Lambda(crop_border)] if crop else []
    return [*steps, T.Resize((size, size), interpolation=T.InterpolationMode.BILINEAR)]


def eval_transform(size: int = INPUT_SIZE, crop: bool = True):
    return T.Compose(
        [*_prepare(size, crop), T.ToTensor(), T.Normalize(IMAGENET_MEAN, IMAGENET_STD)]
    )


def train_transform(size: int = INPUT_SIZE, crop: bool = True):
    # Mild, label-preserving augmentation for fundus photos.
    return T.Compose(
        [
            *_prepare(size, crop),
            T.RandomHorizontalFlip(),
            T.RandomVerticalFlip(),
            T.RandomRotation(20),
            T.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.1),
            T.ToTensor(),
            T.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )
