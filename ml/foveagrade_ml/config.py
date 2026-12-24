"""Settings shared by training and the web backend.

Keep these identical to backend/app/ai/preprocessing.py and backend/app/ai/labels.py,
otherwise the deployed model sees differently prepared images than it was trained on.
"""

CLASS_NAMES = [
    "No Diabetic Retinopathy",
    "Mild Diabetic Retinopathy",
    "Moderate Diabetic Retinopathy",
    "Severe Diabetic Retinopathy",
    "Proliferative Diabetic Retinopathy",
]
NUM_CLASSES = len(CLASS_NAMES)
INPUT_SIZE = 224  # EfficientNet-B0; other networks are listed in INPUT_SIZES
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

# Supported networks and the image size each one is trained at.
INPUT_SIZES = {"efficientnet_b0": 224, "efficientnet_b3": 300}
DEFAULT_ARCHITECTURE = "efficientnet_b3"
GRADCAM_TARGET_LAYER = "features.8"  # last conv block in both networks

# Border cropping: a row or column belongs to the photo when more than BORDER_MIN_SHARE of
# its pixels are brighter than BORDER_THRESHOLD (0-255).
BORDER_THRESHOLD = 15
BORDER_MIN_SHARE = 0.02
