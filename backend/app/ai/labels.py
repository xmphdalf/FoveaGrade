"""The five DR severity classes, in model output order."""

DR_CLASSES: list[str] = [
    "No Diabetic Retinopathy",
    "Mild Diabetic Retinopathy",
    "Moderate Diabetic Retinopathy",
    "Severe Diabetic Retinopathy",
    "Proliferative Diabetic Retinopathy",
]
NUM_CLASSES = len(DR_CLASSES)
