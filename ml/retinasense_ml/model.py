"""EfficientNet-B0 or B3 with a 5-class head (transfer learning).

backend/app/ai/model_def.py builds the same networks for inference; keep the two in step.
"""

import torch
from torch import nn
from torchvision import models

from retinasense_ml.config import DEFAULT_ARCHITECTURE, INPUT_SIZES, NUM_CLASSES


def build_model(
    architecture: str = DEFAULT_ARCHITECTURE, pretrained: bool = True, dropout: float = 0.3
) -> nn.Module:
    if architecture not in INPUT_SIZES:
        raise ValueError(f"Unknown architecture {architecture!r}; use one of {list(INPUT_SIZES)}")
    model = models.get_model(architecture, weights="IMAGENET1K_V1" if pretrained else None)
    in_features = model.classifier[1].in_features  # 1280 for B0, 1536 for B3
    model.classifier = nn.Sequential(nn.Dropout(p=dropout), nn.Linear(in_features, NUM_CLASSES))
    return model


def set_backbone_trainable(model: nn.Module, trainable: bool) -> None:
    """Freeze the pretrained feature extractor for the first epochs, then unfreeze."""
    for p in model.features.parameters():
        p.requires_grad = trainable


def pick_device(requested: str = "auto") -> torch.device:
    if requested != "auto":
        return torch.device(requested)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")
