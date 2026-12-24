"""Generate a tiny SYNTHETIC dataset to check that the scripts run end to end.

The images are drawn circles with dots, not real fundus photos. A model trained on them
means nothing medically; never report its numbers.

  python make_sample_data.py --out data/sample --per-class 12
"""

import argparse
import random
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw


def fake_fundus(grade: int, rng: random.Random, size: int = 320) -> Image.Image:
    img = Image.new("RGB", (size, size), "black")
    d = ImageDraw.Draw(img)
    m = 12
    d.ellipse((m, m, size - m, size - m), fill=(170 + rng.randint(-15, 15), 70, 35))
    d.ellipse(
        (size * 0.62, size * 0.42, size * 0.75, size * 0.55), fill=(240, 200, 140)
    )  # optic disc
    for _ in range(grade * 8):  # more "lesions" for higher grades
        x, y = rng.randint(60, size - 60), rng.randint(60, size - 60)
        r = rng.randint(2, 5)
        d.ellipse(
            (x - r, y - r, x + r, y + r),
            fill=(110, 20, 20) if rng.random() < 0.6 else (235, 220, 120),
        )
    return img


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--out", default="data/sample")
    ap.add_argument("--per-class", type=int, default=12)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    images = Path(args.out) / "images"
    images.mkdir(parents=True, exist_ok=True)
    rows = []
    for grade in range(5):
        for i in range(args.per_class):
            patient = f"p{grade}{i:03d}"
            for eye in ("left", "right"):
                name = f"{patient}_{eye}.png"
                fake_fundus(grade, rng).save(images / name)
                rows.append({"image": name, "label": grade, "patient_id": patient})
    pd.DataFrame(rows).to_csv(Path(args.out) / "labels.csv", index=False)
    print(f"Wrote {len(rows)} synthetic images to {images}")


if __name__ == "__main__":
    main()
