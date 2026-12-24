"""Real-model path: TorchPredictor + Grad-CAM + API integration.

Skipped unless the AI extras are installed (pip install -r requirements-ai.txt).
Uses a randomly initialised network, so it checks the plumbing, not accuracy.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torchvision")
pytest.importorskip("cv2")

from PIL import Image  # noqa: E402

from app.ai.gradcam import GradCAMExplainer  # noqa: E402
from app.ai.inference import TorchPredictor  # noqa: E402
from app.ai.model_def import build_inference_model  # noqa: E402
from app.ai.preprocessing import preprocess  # noqa: E402
from tests.conftest import fundus_png  # noqa: E402


@pytest.fixture(scope="module")
def weights(tmp_path_factory) -> Path:
    torch.manual_seed(0)
    d = tmp_path_factory.mktemp("model")
    torch.save(build_inference_model().state_dict(), d / "best.pt")
    (d / "model_card.json").write_text(
        json.dumps(
            {
                "name": "efficientnet_b0",
                "version": "9.9.9-test",
                "architecture": "efficientnet_b0 (random init, test)",
                "gradcam_target_layer": "features.8",
                "test_metrics": {"accuracy": 0.5, "n_samples": 10},
            }
        )
    )
    return d / "best.pt"


@pytest.fixture(scope="module")
def predictor(weights):
    return TorchPredictor(weights, "efficientnet_b0", "0")


def test_predictor_reads_card_and_outputs_probabilities(predictor):
    assert predictor.model_version == "9.9.9-test"
    assert predictor.evaluation_metrics["accuracy"] == 0.5
    out = predictor.predict(preprocess(Image.new("RGB", (512, 512), (150, 60, 30))))
    assert out.is_stub is False
    assert len(out.probabilities) == 5 and abs(sum(out.probabilities) - 1) < 1e-5


def test_missing_weights_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        TorchPredictor(tmp_path / "nope.pt", "x", "y")


def test_gradcam_outputs(predictor):
    original = Image.new("RGB", (640, 480), (150, 60, 30))
    tensor = preprocess(original)
    result = GradCAMExplainer(predictor).explain(tensor, original, target_class=2)
    assert result is not None
    assert result.cam.shape == (7, 7)
    assert 0.0 <= result.cam.min() and result.cam.max() <= 1.0
    assert result.heatmap.size == (640, 480) and result.overlay.size == (640, 480)
    assert result.target_layer == "features.8"
    # hooks are removed and gradients cleared afterwards
    assert all(p.grad is None for p in predictor.model.parameters())
    assert not predictor.model.features[8]._forward_hooks


def test_api_stores_and_serves_gradcam(client, user_headers, admin_headers, predictor, monkeypatch):
    from app.api.routes import predictions as route

    monkeypatch.setattr(route, "get_predictor", lambda: predictor)
    r = client.post(
        "/api/predictions",
        files={"file": ("eye.png", fundus_png(), "image/png")},
        headers=user_headers,
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["is_stub"] is False
    exp = body["explanations"][0]
    assert exp["method"] == "grad-cam" and exp["target_class"] == body["predicted_class"]
    for url in (exp["overlay_url"], exp["heatmap_url"]):
        img = client.get(url, headers=user_headers)
        assert img.status_code == 200 and img.headers["content-type"] == "image/png"
    assert client.get(exp["overlay_url"]).status_code == 401

    models = client.get("/api/admin/models", headers=admin_headers).json()
    assert models[0]["version"] == "9.9.9-test"
    assert json.loads(models[0]["evaluation_metrics"])["accuracy"] == 0.5


def test_failed_analysis_leaves_no_files(client, user_headers, monkeypatch):
    from app.api.routes import predictions as route
    from app.core.config import get_settings

    class Broken:
        is_stub = False
        model_name, model_version, architecture, evaluation_metrics = "b", "0", None, None

        def predict(self, tensor):
            raise RuntimeError("boom")

    monkeypatch.setattr(route, "get_predictor", lambda: Broken())
    before = set(get_settings().images_dir.iterdir())
    r = client.post(
        "/api/predictions",
        files={"file": ("eye.png", fundus_png(), "image/png")},
        headers=user_headers,
    )
    assert r.status_code == 503
    assert r.json()["detail"] == "The image could not be analyzed at this time. Please try again."
    assert set(get_settings().images_dir.iterdir()) == before
    assert client.get("/api/predictions", headers=user_headers).json() == []


def test_training_and_serving_preprocessing_match():
    """ml/ eval transform and backend preprocess must give the same tensor."""
    ml_dir = Path(__file__).resolve().parents[2] / "ml"
    if not ml_dir.is_dir():
        pytest.skip("ml/ folder not present")
    sys.path.insert(0, str(ml_dir))
    try:
        from retinasense_ml.transforms import eval_transform
    finally:
        sys.path.remove(str(ml_dir))
    rng = np.random.default_rng(0)
    img = Image.fromarray(rng.integers(0, 255, (600, 800, 3), dtype=np.uint8))
    a = eval_transform()(img).numpy()
    b = preprocess(img)
    assert a.shape == b.shape
    assert np.abs(a - b).max() < 1e-4
