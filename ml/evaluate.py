"""Evaluate a trained model on the held-out test split (run once, at the end).

  python evaluate.py --model-dir models/run1 --splits data/splits.csv --images data/images

Writes results/<run name>/: metrics.json, confusion_matrix.png, predictions.csv,
and copies the headline numbers into the model's model_card.json, which the web app shows
to admins.
"""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from retinasense_ml.config import CLASS_NAMES
from retinasense_ml.data import FundusDataset, load_labels
from retinasense_ml.metrics import compute_metrics, plot_confusion_matrix
from retinasense_ml.model import build_model, pick_device
from retinasense_ml.transforms import eval_transform


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--splits", required=True)
    ap.add_argument("--images", required=True)
    ap.add_argument("--split", default="test", choices=["test", "val"])
    ap.add_argument("--results-dir", default="results")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--num-workers", type=int, default=2)
    ap.add_argument("--device", default="auto")
    args = ap.parse_args()

    model_dir = Path(args.model_dir)
    card_path = model_dir / "model_card.json"
    card = json.loads(card_path.read_text())
    device = pick_device(args.device)

    model = build_model(card["name"], pretrained=False)
    model.load_state_dict(
        torch.load(model_dir / card.get("weights_file", "best.pt"), map_location="cpu")
    )
    model.to(device).eval()

    df = load_labels(args.splits)
    df = df[df["split"] == args.split].reset_index(drop=True)
    loader = DataLoader(
        FundusDataset(
            df, args.images, eval_transform(card["input_size"], card.get("crop_border", False))
        ),
        batch_size=args.batch_size,
        num_workers=args.num_workers,
    )

    probs, started = [], time.perf_counter()
    with torch.no_grad():
        for images, _ in loader:
            probs.append(torch.softmax(model(images.to(device)), 1).cpu())
    seconds = time.perf_counter() - started
    probs = torch.cat(probs)
    y_pred = probs.argmax(1).tolist()

    metrics = compute_metrics(df["label"].tolist(), y_pred)
    metrics["split"] = args.split
    metrics["avg_inference_ms_per_image"] = round(1000 * seconds / max(len(df), 1), 2)
    metrics["device"] = str(device)
    metrics["evaluated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")

    results = Path(args.results_dir) / model_dir.name
    results.mkdir(parents=True, exist_ok=True)
    (results / "metrics.json").write_text(json.dumps(metrics, indent=2))
    plot_confusion_matrix(metrics["confusion_matrix"], results / "confusion_matrix.png")
    pred_df = df[["image", "label"]].copy()
    pred_df["predicted"] = y_pred
    for i in range(len(CLASS_NAMES)):
        pred_df[f"p_{i}"] = probs[:, i].numpy().round(5)
    pred_df.to_csv(results / "predictions.csv", index=False)

    if args.split == "test":
        card["test_metrics"] = {
            k: metrics[k]
            for k in (
                "n_samples",
                "accuracy",
                "quadratic_weighted_kappa",
                "macro_precision",
                "macro_recall",
                "macro_f1",
                "avg_inference_ms_per_image",
                "evaluated_at",
            )
        }
        card["test_metrics"]["referable_dr"] = metrics["referable_dr"]
        card_path.write_text(json.dumps(card, indent=2))

    def fmt(x):
        return "n/a" if x is None else f"{x:.3f}"

    print(f"{args.split} set: {len(df)} images")
    print(
        f"accuracy {fmt(metrics['accuracy'])}"
        f" | QWK {fmt(metrics['quadratic_weighted_kappa'])}"
        f" | macro F1 {fmt(metrics['macro_f1'])}"
    )
    for name, m in metrics["per_class"].items():
        print(
            f"  {name:38s} P {fmt(m['precision'])}  R {fmt(m['recall'])}"
            f"  F1 {fmt(m['f1'])}  n={m['support']}"
        )
    print(f"Results saved in {results}")


if __name__ == "__main__":
    main()
