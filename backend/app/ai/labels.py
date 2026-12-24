"""The five DR severity classes from SRD 10.3, in model output order."""

DR_CLASSES: list[str] = [
    "No Diabetic Retinopathy",
    "Mild Diabetic Retinopathy",
    "Moderate Diabetic Retinopathy",
    "Severe Diabetic Retinopathy",
    "Proliferative Diabetic Retinopathy",
]
NUM_CLASSES = len(DR_CLASSES)
