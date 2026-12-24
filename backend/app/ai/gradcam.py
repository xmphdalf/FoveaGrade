"""Grad-CAM explanations for predictions.

How it works:
  1. Hooks on the last convolutional block (EfficientNet `features.8`) record its
     activations on the forward pass and their gradients on the backward pass.
  2. The score of the target class (the predicted grade) is back-propagated.
  3. Each activation channel is weighted by its mean gradient; the weighted sum, passed
     through ReLU, is the class activation map (7x7 for a 224x224 input, 10x10 for 300x300).
  4. The map is normalised to 0..1, resized to the part of the photo the model saw, coloured
     with OpenCV's JET colour map (the heatmap) and blended with the photo (the overlay).

The highlighted regions show where the model's evidence came from. They are not a
segmentation of lesions and must be read as decision support only.
"""

from dataclasses import dataclass

import numpy as np
from PIL import Image

from app.ai.preprocessing import border_box

MAX_OUTPUT_SIDE = 1024  # keep saved PNGs reasonably small


@dataclass
class GradCAMResult:
    target_class: int
    target_layer: str
    cam: np.ndarray  # float32 0..1 at model resolution
    heatmap: Image.Image
    overlay: Image.Image


class GradCAMExplainer:
    def __init__(self, predictor, target_layer: str | None = None, overlay_alpha: float = 0.4):
        self.predictor = predictor
        self.target_layer = target_layer or getattr(predictor, "target_layer", "features.8")
        self.overlay_alpha = overlay_alpha

    @property
    def supported(self) -> bool:
        return not getattr(self.predictor, "is_stub", True) and hasattr(self.predictor, "model")

    def explain(
        self, tensor: np.ndarray, original: Image.Image, target_class: int
    ) -> GradCAMResult | None:
        if not self.supported:
            return None
        cam = self._compute_cam(tensor, target_class)
        cropped = getattr(self.predictor, "crop_border", False)
        box = border_box(original) if cropped else (0, 0, *original.size)
        heatmap, overlay = self._render(cam, original, box)
        return GradCAMResult(target_class, self.target_layer, cam, heatmap, overlay)

    def _compute_cam(self, tensor: np.ndarray, target_class: int) -> np.ndarray:
        import torch

        model = self.predictor.model
        layer = model.get_submodule(self.target_layer)
        store: dict = {}

        def fwd_hook(_module, _inp, out):
            store["act"] = out
            out.register_hook(lambda grad: store.__setitem__("grad", grad))

        with self.predictor.lock:
            handle = layer.register_forward_hook(fwd_hook)
            try:
                model.zero_grad(set_to_none=True)
                batch = torch.from_numpy(tensor).unsqueeze(0).to(self.predictor.device)
                batch.requires_grad_(True)  # ensures a graph even if weights are frozen
                with torch.enable_grad():
                    logits = model(batch)
                    logits[0, target_class].backward()
            finally:
                handle.remove()
                model.zero_grad(set_to_none=True)

        act = store["act"].detach()[0]  # (C, H, W)
        grad = store["grad"].detach()[0]  # (C, H, W)
        weights = grad.mean(dim=(1, 2))  # (C,)
        cam = torch.relu((weights[:, None, None] * act).sum(0)).cpu().numpy()
        if cam.max() > 0:
            cam = cam / cam.max()
        return cam.astype(np.float32)

    def _render(
        self, cam: np.ndarray, original: Image.Image, box: tuple[int, int, int, int]
    ) -> tuple[Image.Image, Image.Image]:
        import cv2

        image = original.convert("RGB")
        if max(image.size) > MAX_OUTPUT_SIDE:
            image.thumbnail((MAX_OUTPUT_SIDE, MAX_OUTPUT_SIDE))
        w, h = image.size
        # The map covers only the box the model saw; the cropped border stays at zero.
        sx, sy = w / original.width, h / original.height
        left, right = round(box[0] * sx), round(box[2] * sx)
        top, bottom = round(box[1] * sy), round(box[3] * sy)
        cam_up = np.zeros((h, w), dtype=np.float32)
        cam_up[top:bottom, left:right] = cv2.resize(
            cam, (right - left, bottom - top), interpolation=cv2.INTER_CUBIC
        )
        cam_u8 = np.uint8(255 * np.clip(cam_up, 0, 1))
        heat_bgr = cv2.applyColorMap(cam_u8, cv2.COLORMAP_JET)
        heat_rgb = cv2.cvtColor(heat_bgr, cv2.COLOR_BGR2RGB)
        photo = np.asarray(image, dtype=np.uint8)
        overlay = cv2.addWeighted(photo, 1 - self.overlay_alpha, heat_rgb, self.overlay_alpha, 0)
        return Image.fromarray(heat_rgb), Image.fromarray(overlay)
