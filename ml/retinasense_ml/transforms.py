"""Image transforms.

`eval_transform` must match backend/app/ai/preprocessing.preprocess (resize to 224x224 with
bilinear filtering, scale to 0-1, ImageNet normalisation). Augmentation is only used in training.
"""

from torchvision import transforms as T

from retinasense_ml.config import IMAGENET_MEAN, IMAGENET_STD, INPUT_SIZE


def eval_transform(size: int = INPUT_SIZE):
    return T.Compose(
        [
            T.Resize((size, size), interpolation=T.InterpolationMode.BILINEAR),
            T.ToTensor(),
            T.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )


def train_transform(size: int = INPUT_SIZE):
    # Mild, label-preserving augmentation for fundus photos.
    return T.Compose(
        [
            T.Resize((size, size), interpolation=T.InterpolationMode.BILINEAR),
            T.RandomHorizontalFlip(),
            T.RandomVerticalFlip(),
            T.RandomRotation(20),
            T.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.1),
            T.ToTensor(),
            T.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )
