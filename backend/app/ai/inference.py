"""Model inference behind one small interface.

`get_predictor()` loads the model once per process, not on every request.
Set AI_BACKEND=torch and MODEL_WEIGHTS_PATH to the trained best.pt to use the real model.
"""

import hashlib
import json
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import numpy as np

from app.ai.labels import DR_CLASSES, NUM_CLASSES
from app.core.config import get_settings


@dataclass
class PredictionOutput:
    probabilities: list[float]  # one per DR class, sums to 1
    model_name: str
    model_version: str
    is_stub: bool = False

    @property
    def predicted_class(self) -> int:
        return int(np.argmax(self.probabilities))

    @property
    def predicted_label(self) -> str:
        return DR_CLASSES[self.predicted_class]

    @property
    def confidence(self) -> float:
        return float(max(self.probabilities))


class Predictor(Protocol):
    model_name: str
    model_version: str
    architecture: str | None
    evaluation_metrics: dict | None
    is_stub: bool

    def predict(self, tensor: np.ndarray) -> PredictionOutput: ...


class StubPredictor:
    """Placeholder used when no trained model is configured. NOT a real prediction.

    Returns deterministic pseudo-probabilities derived from the image pixels, so the same
    image always gives the same output. Every result is flagged `is_stub` and shown as
    demo output in the UI.
    """

    is_stub = True
    architecture = "none (placeholder)"
    evaluation_metrics = None

    def __init__(self, model_name: str = "stub", model_version: str = "0.0.0-stub"):
        self.model_name = model_name
        self.model_version = model_version

    def predict(self, tensor: np.ndarray) -> PredictionOutput:
        seed = int.from_bytes(hashlib.sha256(tensor.tobytes()).digest()[:8], "big")
        logits = np.random.default_rng(seed).normal(size=NUM_CLASSES)
        exp = np.exp(logits - logits.max())
        probs = (exp / exp.sum()).round(6)
        probs[-1] = 1.0 - probs[:-1].sum()
        return PredictionOutput(
            probabilities=[float(p) for p in probs],
            model_name=self.model_name,
            model_version=self.model_version,
            is_stub=True,
        )


class TorchPredictor:
    """EfficientNet fine-tuned for 5-class DR grading (trained with ml/train.py).

    Reads `model_card.json` next to the weights file for the network, image
    preparation, version and evaluation results.
    The model runs on CPU by default; one lock serialises inference and Grad-CAM, because
    Grad-CAM attaches hooks to the shared model.
    """

    is_stub = False

    def __init__(
        self, weights_path: str | Path, model_name: str, model_version: str, device: str = "cpu"
    ):
        import torch

        from app.ai.model_def import build_inference_model

        weights_path = Path(weights_path)
        if not weights_path.is_file():
            raise FileNotFoundError(f"Model weights not found: {weights_path}")
        card_path = weights_path.with_name("model_card.json")
        card = json.loads(card_path.read_text()) if card_path.is_file() else {}

        self.model_name = card.get("name", model_name)
        self.model_version = card.get("version", model_version)
        self.architecture = card.get("architecture", model_name)
        self.evaluation_metrics = card.get("test_metrics")
        self.target_layer = card.get("gradcam_target_layer", "features.8")
        self.input_size = int(card.get("input_size", 224))
        self.crop_border = bool(card.get("crop_border", False))
        self.device = torch.device(device)
        self.lock = threading.Lock()

        model = build_inference_model(self.model_name)
        state = torch.load(weights_path, map_location="cpu", weights_only=True)
        model.load_state_dict(state)
        self.model = model.to(self.device).eval()

    def predict(self, tensor: np.ndarray) -> PredictionOutput:
        import torch

        with self.lock, torch.no_grad():
            batch = torch.from_numpy(tensor).unsqueeze(0).to(self.device)
            probs = torch.softmax(self.model(batch), dim=1)[0].cpu().numpy().astype(np.float64)
        return PredictionOutput(
            probabilities=[float(p) for p in probs],
            model_name=self.model_name,
            model_version=self.model_version,
        )


@lru_cache
def get_predictor() -> Predictor:
    settings = get_settings()
    if settings.ai_backend == "torch":
        if settings.model_weights_path is None:
            raise RuntimeError("AI_BACKEND=torch needs MODEL_WEIGHTS_PATH")
        return TorchPredictor(
            settings.model_weights_path,
            settings.model_name,
            settings.model_version,
            settings.model_device,
        )
    return StubPredictor()
