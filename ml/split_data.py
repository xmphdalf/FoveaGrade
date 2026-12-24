"""Create the train / validation / test split once and save it, so every run uses the same split.

python split_data.py --labels data/labels.csv --images data/images --output data/splits.csv
"""

import argparse

from retinasense_ml.data import (
    check_images_exist,
    class_distribution,
    drop_duplicates,
    load_labels,
    split_dataset,
)


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--labels", required=True)
    ap.add_argument("--images", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--val-size", type=float, default=0.15)
    ap.add_argument("--test-size", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    df = load_labels(args.labels)
    missing = check_images_exist(df, args.images)
    if missing:
        raise SystemExit(f"{len(missing)} image files not found, e.g. {missing[:3]}")
    df, copies, conflicts = drop_duplicates(df, args.images)
    print(f"Removed {copies} duplicate images and {conflicts} copies with conflicting grades")
    df = split_dataset(df, args.val_size, args.test_size, args.seed)
    df.to_csv(args.output, index=False)

    print(f"Wrote {args.output}")
    if "patient_id" in df.columns:
        overlap = (df.groupby("patient_id")["split"].nunique() > 1).sum()
        print(f"Patients in more than one split: {overlap} (should be 0)")
    print("\nImages per grade and split (copy into DATASET_CARD.md):")
    print(class_distribution(df).to_string())


if __name__ == "__main__":
    main()
