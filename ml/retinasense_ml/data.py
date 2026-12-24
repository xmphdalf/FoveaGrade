"""Label files, patient-safe splits and the PyTorch dataset.

Standard label CSV used by every script (one row per image):

    image,label,patient_id
    10_left.jpeg,0,10
    10_right.jpeg,2,10

- image:      file name relative to the images folder
- label:      DR grade 0-4 (see config.CLASS_NAMES)
- patient_id: optional, but use it whenever the dataset has it (EyePACS has two eyes per
              patient). Splits then keep all of a patient's images on one side.

`prepare_labels.py` converts common public dataset formats into this layout.
"""

import hashlib
from pathlib import Path

import pandas as pd
from PIL import Image
from sklearn.model_selection import StratifiedGroupKFold, train_test_split
from torch.utils.data import Dataset

from retinasense_ml.config import NUM_CLASSES

REQUIRED = {"image", "label"}


def load_labels(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"{csv_path} is missing column(s): {', '.join(sorted(missing))}")
    df["label"] = df["label"].astype(int)
    bad = df[~df["label"].between(0, NUM_CLASSES - 1)]
    if len(bad):
        raise ValueError(f"{len(bad)} rows have a label outside 0-{NUM_CLASSES - 1}")
    return df


def check_images_exist(df: pd.DataFrame, images_dir: str | Path) -> list[str]:
    images_dir = Path(images_dir)
    return [name for name in df["image"] if not (images_dir / name).is_file()]


def drop_duplicates(df: pd.DataFrame, images_dir: str | Path) -> tuple[pd.DataFrame, int, int]:
    """Remove byte-identical image files, so a copy cannot end up in both train and test.

    Copies with the same grade are reduced to one. When copies disagree on the grade there is
    no way to tell which is right, so all of them are removed.
    Returns the cleaned table, the number of extra copies and the number of conflicting rows.
    """
    images_dir = Path(images_dir)
    digest = df["image"].map(
        lambda name: hashlib.sha256((images_dir / name).read_bytes()).hexdigest()
    )
    conflicting = df.groupby(digest)["label"].transform("nunique") > 1
    extra = digest.duplicated() & ~conflicting
    clean = df[~conflicting & ~extra].reset_index(drop=True)
    return clean, int(extra.sum()), int(conflicting.sum())


def split_dataset(
    df: pd.DataFrame, val_size: float = 0.15, test_size: float = 0.15, seed: int = 42
) -> pd.DataFrame:
    """Adds a `split` column (train / val / test), stratified by label.

    With a patient_id column, the split is grouped so no patient appears in two splits.
    """
    df = df.copy().reset_index(drop=True)
    if "patient_id" in df.columns and df["patient_id"].notna().all():
        test_idx = _grouped_holdout(df, test_size, seed)
        rest = df.drop(index=test_idx)
        val_idx = _grouped_holdout(rest, val_size / (1 - test_size), seed + 1)
    else:
        rest_idx, test_idx = train_test_split(
            df.index, test_size=test_size, stratify=df["label"], random_state=seed
        )
        rest = df.loc[rest_idx]
        _, val_idx = train_test_split(
            rest.index,
            test_size=val_size / (1 - test_size),
            stratify=rest["label"],
            random_state=seed + 1,
        )
    df["split"] = "train"
    df.loc[val_idx, "split"] = "val"
    df.loc[test_idx, "split"] = "test"
    return df


def _grouped_holdout(df: pd.DataFrame, fraction: float, seed: int):
    n_splits = max(2, round(1 / fraction))
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    _, hold = next(splitter.split(df, df["label"], groups=df["patient_id"]))
    return df.index[hold]


def class_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Counts per split and class, for the dataset card."""
    table = pd.crosstab(df["label"], df.get("split", pd.Series("all", index=df.index)))
    return table.reindex(range(NUM_CLASSES), fill_value=0)


class FundusDataset(Dataset):
    def __init__(self, df: pd.DataFrame, images_dir: str | Path, transform):
        self.images = df["image"].tolist()
        self.labels = df["label"].astype(int).tolist()
        self.images_dir = Path(images_dir)
        self.transform = transform

    def __len__(self) -> int:
        return len(self.images)

    def __getitem__(self, i: int):
        with Image.open(self.images_dir / self.images[i]) as img:
            image = img.convert("RGB")
        return self.transform(image), self.labels[i]
