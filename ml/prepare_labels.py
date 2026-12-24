"""Convert a public dataset's label file into the standard CSV (image,label,patient_id).

Examples:
  # APTOS 2019 Blindness Detection (Kaggle): train.csv has id_code,diagnosis; images are PNG
  python prepare_labels.py --format aptos --input data/aptos/train.csv --output data/labels.csv

  # EyePACS / Kaggle DR 2015: trainLabels.csv has image,level; "10_left" -> patient 10
  python prepare_labels.py --format eyepacs \
      --input data/eyepacs/trainLabels.csv --output data/labels.csv

  # Any CSV: name the image and grade columns (and optionally a patient column)
  python prepare_labels.py --format generic --input my.csv \
      --image-col file --label-col grade --output data/labels.csv
"""

import argparse

import pandas as pd

from retinasense_ml.data import load_labels


def convert(df: pd.DataFrame, fmt: str, args) -> pd.DataFrame:
    if fmt == "aptos":
        out = pd.DataFrame({"image": df["id_code"].astype(str) + ".png", "label": df["diagnosis"]})
    elif fmt == "eyepacs":
        names = df["image"].astype(str)
        out = pd.DataFrame(
            {
                "image": names + args.extension,
                "label": df["level"],
                "patient_id": names.str.split("_").str[0],
            }
        )
    else:
        out = pd.DataFrame({"image": df[args.image_col].astype(str), "label": df[args.label_col]})
        if args.patient_col:
            out["patient_id"] = df[args.patient_col]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--format", choices=["aptos", "eyepacs", "generic"], required=True)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--extension", default=".jpeg", help="eyepacs: image file extension")
    ap.add_argument("--image-col")
    ap.add_argument("--label-col")
    ap.add_argument("--patient-col")
    args = ap.parse_args()
    if args.format == "generic" and not (args.image_col and args.label_col):
        ap.error("--format generic needs --image-col and --label-col")

    out = convert(pd.read_csv(args.input), args.format, args)
    out.to_csv(args.output, index=False)
    df = load_labels(args.output)  # validates
    print(f"Wrote {len(df)} rows to {args.output}")
    print(df["label"].value_counts().sort_index().rename("images per grade").to_string())


if __name__ == "__main__":
    main()
