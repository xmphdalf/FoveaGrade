"""Network definition for inference. Must match ml/retinasense_ml/model.py (build_model)."""

from app.ai.labels import NUM_CLASSES


def build_inference_model(dropout: float = 0.3):
    import torch.nn as nn
    from torchvision import models

    model = models.efficientnet_b0(weights=None)
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(nn.Dropout(p=dropout), nn.Linear(in_features, NUM_CLASSES))
    return model
