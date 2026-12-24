"""Network definition for inference. Must match ml/retinasense_ml/model.py (build_model)."""

from app.ai.labels import NUM_CLASSES

ARCHITECTURES = ("efficientnet_b0", "efficientnet_b3")


def build_inference_model(architecture: str = "efficientnet_b0", dropout: float = 0.3):
    import torch.nn as nn
    from torchvision import models

    if architecture not in ARCHITECTURES:
        raise ValueError(f"Unknown architecture {architecture!r}; use one of {ARCHITECTURES}")
    model = models.get_model(architecture, weights=None)
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(p=dropout), nn.Linear(in_features, NUM_CLASSES))
    return model
