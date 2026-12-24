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
INPUT_SIZE = 224
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
ARCHITECTURE = "efficientnet_b0"
GRADCAM_TARGET_LAYER = "features.8"  # last conv block of EfficientNet-B0
