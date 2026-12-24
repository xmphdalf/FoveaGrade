import numpy as np
import pytest
from PIL import Image

from app.ai.gradcam import GradCAMExplainer
from app.ai.inference import StubPredictor
from app.ai.labels import DR_CLASSES
from app.ai.preprocessing import ImageValidationError, border_box, preprocess, validate_image_bytes
from tests.conftest import fundus_png

OPTS = dict(allowed_mime_types=["image/png", "image/jpeg"], max_bytes=1024 * 1024, min_side_px=224)


def test_five_classes():
    assert len(DR_CLASSES) == 5
    assert DR_CLASSES[0] == "No Diabetic Retinopathy"
    assert DR_CLASSES[4] == "Proliferative Diabetic Retinopathy"


def test_validate_accepts_png_and_jpeg():
    assert validate_image_bytes(fundus_png(), **OPTS).mime_type == "image/png"
    assert validate_image_bytes(fundus_png(fmt="JPEG"), **OPTS).mime_type == "image/jpeg"


def test_validate_rejects_bad_input():
    with pytest.raises(ImageValidationError):
        validate_image_bytes(b"", **OPTS)
    with pytest.raises(ImageValidationError):
        validate_image_bytes(fundus_png()[:100], **OPTS)  # truncated


def test_preprocess_shape_and_normalisation():
    arr = preprocess(Image.new("RGB", (800, 600), (128, 128, 128)))
    assert arr.shape == (3, 224, 224) and arr.dtype == np.float32
    assert abs(float(arr.mean())) < 0.5


def test_border_box():
    photo = Image.new("RGB", (800, 600), (3, 2, 2))
    photo.paste((150, 60, 30), (100, 50, 700, 550))
    assert border_box(photo) == (100, 50, 700, 550)
    # nothing bright enough, or only a small spot: keep the whole image
    assert border_box(Image.new("RGB", (800, 600))) == (0, 0, 800, 600)
    spot = Image.new("RGB", (800, 600))
    spot.paste((255, 255, 255), (10, 10, 60, 60))
    assert border_box(spot) == (0, 0, 800, 600)


def test_stub_predictor_is_flagged():
    out = StubPredictor().predict(np.zeros((3, 224, 224), np.float32))
    assert out.is_stub and len(out.probabilities) == 5
    assert abs(sum(out.probabilities) - 1) < 1e-6


def test_gradcam_skipped_for_stub():
    explainer = GradCAMExplainer(StubPredictor())
    assert explainer.supported is False
    assert (
        explainer.explain(np.zeros((3, 224, 224), np.float32), Image.new("RGB", (224, 224)), 0)
        is None
    )
