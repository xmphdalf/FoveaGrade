"""Fine-tune EfficientNet-B3 (or B0) for 5-class DR grading.

  python train.py --splits data/splits.csv --images data/images --out models/run1 --version 1.0.0

Writes to --out:
  best.pt          weights (state_dict) of the epoch with the best validation kappa
  model_card.json  architecture, preprocessing, version and training summary
  history.csv      loss / accuracy / kappa per epoch

Run on a GPU (Kaggle or Colab notebooks are free). CPU works but is very slow for real data.
"""

import argparse
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader

from retinasense_ml.config import (
    CLASS_NAMES,
    DEFAULT_ARCHITECTURE,
    GRADCAM_TARGET_LAYER,
    IMAGENET_MEAN,
    IMAGENET_STD,
    INPUT_SIZES,
    NUM_CLASSES,
)
from retinasense_ml.data import FundusDataset, load_labels
from retinasense_ml.metrics import compute_metrics
from retinasense_ml.model import build_model, pick_device, set_backbone_trainable
from retinasense_ml.transforms import eval_transform, train_transform


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def class_weights(labels: list[int]) -> torch.Tensor:
    counts = np.bincount(labels, minlength=NUM_CLASSES).astype(np.float64)
    counts[counts == 0] = 1.0
    weights = counts.sum() / (NUM_CLASSES * counts)
    return torch.tensor(weights, dtype=torch.float32)


def run_epoch(model, loader, criterion, device, optimizer=None, scaler=None):
    training = optimizer is not None
    model.train(training)
    total_loss, y_true, y_pred = 0.0, [], []
    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        with (
            torch.set_grad_enabled(training),
            torch.autocast(device_type=device.type, enabled=scaler is not None),
        ):
            logits = model(images)
            loss = criterion(logits, labels)
        if training:
            optimizer.zero_grad(set_to_none=True)
            if scaler is not None:
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
            else:
                loss.backward()
                optimizer.step()
        total_loss += loss.item() * len(labels)
        y_true += labels.tolist()
        y_pred += logits.argmax(1).tolist()
    return total_loss / max(len(y_true), 1), compute_metrics(y_true, y_pred)


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--splits", required=True, help="CSV from split_data.py (has a split column)")
    ap.add_argument("--images", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default="1.0.0")
    ap.add_argument("--arch", default=DEFAULT_ARCHITECTURE, choices=list(INPUT_SIZES))
    ap.add_argument("--no-crop", action="store_true", help="keep the black border")
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--freeze-epochs", type=int, default=2, help="train only the new head first")
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--weight-decay", type=float, default=1e-4)
    ap.add_argument("--patience", type=int, default=4, help="early stopping on validation kappa")
    ap.add_argument("--no-class-weights", action="store_true")
    ap.add_argument("--no-pretrained", action="store_true", help="random init (testing only)")
    ap.add_argument("--num-workers", type=int, default=2)
    ap.add_argument("--device", default="auto")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dataset-name", default="unspecified", help="recorded in model_card.json")
    args = ap.parse_args()

    size, crop = INPUT_SIZES[args.arch], not args.no_crop
    seed_everything(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    device = pick_device(args.device)

    df = load_labels(args.splits)
    if "split" not in df.columns:
        raise SystemExit("No split column. Run split_data.py first.")
    train_df, val_df = df[df.split == "train"], df[df.split == "val"]
    print(f"Device {device} | train {len(train_df)} | val {len(val_df)} images")

    loader_opts = dict(
        batch_size=args.batch_size, num_workers=args.num_workers, pin_memory=device.type == "cuda"
    )
    train_loader = DataLoader(
        FundusDataset(train_df, args.images, train_transform(size, crop)),
        shuffle=True,
        **loader_opts,
    )
    val_loader = DataLoader(
        FundusDataset(val_df, args.images, eval_transform(size, crop)), shuffle=False, **loader_opts
    )

    model = build_model(args.arch, pretrained=not args.no_pretrained).to(device)
    weights = (
        None if args.no_class_weights else class_weights(train_df["label"].tolist()).to(device)
    )
    criterion = nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(args.epochs, 1))
    scaler = torch.amp.GradScaler("cuda") if device.type == "cuda" else None

    history, best_score, best_epoch, stale = [], -float("inf"), 0, 0
    started = time.time()
    for epoch in range(1, args.epochs + 1):
        set_backbone_trainable(model, epoch > args.freeze_epochs)
        t0 = time.time()
        train_loss, train_m = run_epoch(model, train_loader, criterion, device, optimizer, scaler)
        val_loss, val_m = run_epoch(model, val_loader, criterion, device)
        scheduler.step()
        kappa = val_m["quadratic_weighted_kappa"]
        score = kappa if kappa is not None else val_m["accuracy"]
        row = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "train_acc": round(train_m["accuracy"], 4),
            "val_loss": round(val_loss, 4),
            "val_acc": round(val_m["accuracy"], 4),
            "val_kappa": None if kappa is None else round(kappa, 4),
            "val_macro_f1": round(val_m["macro_f1"], 4),
            "seconds": round(time.time() - t0, 1),
        }
        history.append(row)
        print(" | ".join(f"{k} {v}" for k, v in row.items()))
        if score > best_score:
            best_score, best_epoch, stale = score, epoch, 0
            torch.save(model.state_dict(), out / "best.pt")
        else:
            stale += 1
            if stale >= args.patience:
                print(f"Early stopping: no improvement for {args.patience} epochs")
                break

    pd.DataFrame(history).to_csv(out / "history.csv", index=False)
    card = {
        "name": args.arch,
        "version": args.version,
        "architecture": f"{args.arch} (ImageNet pretrained, fine-tuned)"
        if not args.no_pretrained
        else f"{args.arch} (random init)",
        "weights_file": "best.pt",
        "classes": CLASS_NAMES,
        "input_size": size,
        "crop_border": crop,
        "normalization": {"mean": IMAGENET_MEAN, "std": IMAGENET_STD},
        "gradcam_target_layer": GRADCAM_TARGET_LAYER,
        "dataset": args.dataset_name,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "training": {
            "train_images": len(train_df),
            "val_images": len(val_df),
            "epochs_run": len(history),
            "best_epoch": best_epoch,
            "best_val_kappa": history[best_epoch - 1]["val_kappa"] if best_epoch else None,
            "best_val_accuracy": history[best_epoch - 1]["val_acc"] if best_epoch else None,
            "class_weights": not args.no_class_weights,
            "lr": args.lr,
            "batch_size": args.batch_size,
            "minutes": round((time.time() - started) / 60, 1),
            "device": str(device),
        },
        "test_metrics": None,
        "note": "Validation numbers guide training only. Report test-set results from evaluate.py.",
    }
    (out / "model_card.json").write_text(json.dumps(card, indent=2))
    print(f"Saved best model (epoch {best_epoch}) to {out / 'best.pt'}")
    print(
        f"Next: python evaluate.py --model-dir {out} --splits {args.splits} --images {args.images}"
    )


if __name__ == "__main__":
    main()
