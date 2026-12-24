"""Classification metrics (SRD section 10.6, section 19.2)."""

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    cohen_kappa_score,
    confusion_matrix,
    precision_recall_fscore_support,
)

from retinasense_ml.config import CLASS_NAMES, NUM_CLASSES


def compute_metrics(y_true, y_pred) -> dict:
    labels = list(range(NUM_CLASSES))
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    p, r, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average=None, zero_division=0
    )
    macro = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="macro", zero_division=0
    )
    weighted = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="weighted", zero_division=0
    )
    # "Referable DR" (grade 2+) is the usual screening threshold; report it too.
    ref_true, ref_pred = y_true >= 2, y_pred >= 2
    tp = int((ref_true & ref_pred).sum())
    tn = int((~ref_true & ~ref_pred).sum())
    fp = int((~ref_true & ref_pred).sum())
    fn = int((ref_true & ~ref_pred).sum())
    return {
        "n_samples": int(len(y_true)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "quadratic_weighted_kappa": _safe_kappa(y_true, y_pred),
        "macro_precision": float(macro[0]),
        "macro_recall": float(macro[1]),
        "macro_f1": float(macro[2]),
        "weighted_f1": float(weighted[2]),
        "per_class": {
            CLASS_NAMES[i]: {
                "precision": float(p[i]),
                "recall": float(r[i]),
                "f1": float(f1[i]),
                "support": int(support[i]),
            }
            for i in labels
        },
        "referable_dr": {
            "sensitivity": tp / (tp + fn) if tp + fn else None,
            "specificity": tn / (tn + fp) if tn + fp else None,
        },
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
    }


def _safe_kappa(y_true, y_pred) -> float | None:
    if len(set(y_true) | set(y_pred)) < 2:
        return None
    return float(cohen_kappa_score(y_true, y_pred, weights="quadratic"))


def plot_confusion_matrix(matrix, path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    matrix = np.asarray(matrix)
    short = ["No DR", "Mild", "Moderate", "Severe", "Proliferative"]
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(matrix, cmap="Blues")
    ax.set_xticks(range(NUM_CLASSES), short, rotation=30, ha="right")
    ax.set_yticks(range(NUM_CLASSES), short)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    for i in range(NUM_CLASSES):
        for j in range(NUM_CLASSES):
            v = matrix[i, j]
            ax.text(
                j,
                i,
                v,
                ha="center",
                va="center",
                color="white" if v > matrix.max() / 2 else "black",
            )
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
