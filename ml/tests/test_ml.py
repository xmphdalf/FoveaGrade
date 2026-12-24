"""Quick checks for the training code. Run from ml/:  python -m pytest tests"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from retinasense_ml.data import drop_duplicates, split_dataset
from retinasense_ml.metrics import compute_metrics

ML_DIR = Path(__file__).resolve().parents[1]


def test_metrics_perfect_and_off_by_one():
    y = [0, 1, 2, 3, 4] * 4
    m = compute_metrics(y, y)
    assert m["accuracy"] == 1.0 and m["quadratic_weighted_kappa"] == pytest.approx(1.0)
    assert np.trace(np.array(m["confusion_matrix"])) == 20
    off = compute_metrics(y, [min(v + 1, 4) for v in y])
    assert off["accuracy"] < 1.0 and off["quadratic_weighted_kappa"] > 0.5
    assert m["referable_dr"]["sensitivity"] == 1.0


def test_split_keeps_patients_together():
    rows = [
        {"image": f"{p}_{e}.png", "label": p % 5, "patient_id": p}
        for p in range(200)
        for e in ("l", "r")
    ]
    df = split_dataset(pd.DataFrame(rows), seed=1)
    assert set(df["split"]) == {"train", "val", "test"}
    assert (df.groupby("patient_id")["split"].nunique() == 1).all()
    share = df["split"].value_counts(normalize=True)
    assert 0.08 < share["test"] < 0.25 and 0.08 < share["val"] < 0.25


def test_split_without_patient_ids_is_stratified():
    df = split_dataset(
        pd.DataFrame(
            {"image": [f"{i}.png" for i in range(500)], "label": [i % 5 for i in range(500)]}
        )
    )
    counts = pd.crosstab(df["label"], df["split"])
    assert (counts["test"] > 0).all() and (counts["val"] > 0).all()


def test_duplicates_are_removed(tmp_path):
    files = {"a.png": b"1", "a_copy.png": b"1", "b.png": b"2", "b_other.png": b"2", "c.png": b"3"}
    for name, content in files.items():
        (tmp_path / name).write_bytes(content)
    df = pd.DataFrame({"image": list(files), "label": [0, 0, 1, 3, 4]})
    clean, copies, conflicts = drop_duplicates(df, tmp_path)
    assert clean["image"].tolist() == ["a.png", "c.png"]
    assert (copies, conflicts) == (1, 2)


@pytest.mark.slow
@pytest.mark.parametrize("arch, size", [("efficientnet_b0", 224), ("efficientnet_b3", 300)])
def test_end_to_end_scripts(tmp_path, arch, size):
    """make_sample_data -> split_data -> train (1 epoch, random init) -> evaluate."""
    pytest.importorskip("torch")

    def run(*args):
        subprocess.run([sys.executable, *args], cwd=ML_DIR, check=True, capture_output=True)

    data, model, results = tmp_path / "data", tmp_path / "model", tmp_path / "results"
    run("make_sample_data.py", "--out", str(data), "--per-class", "4")
    run(
        "split_data.py",
        "--labels",
        str(data / "labels.csv"),
        "--images",
        str(data / "images"),
        "--output",
        str(data / "splits.csv"),
    )
    run(
        "train.py",
        "--splits",
        str(data / "splits.csv"),
        "--images",
        str(data / "images"),
        "--out",
        str(model),
        "--arch",
        arch,
        "--epochs",
        "1",
        "--batch-size",
        "8",
        "--no-pretrained",
        "--num-workers",
        "0",
    )
    run(
        "evaluate.py",
        "--model-dir",
        str(model),
        "--splits",
        str(data / "splits.csv"),
        "--images",
        str(data / "images"),
        "--results-dir",
        str(results),
        "--num-workers",
        "0",
    )
    assert (model / "best.pt").is_file()
    assert (results / "model" / "metrics.json").is_file()
    assert (results / "model" / "confusion_matrix.png").is_file()
    card = json.loads((model / "model_card.json").read_text())
    assert card["test_metrics"]["n_samples"] > 0
    assert (card["name"], card["input_size"], card["crop_border"]) == (arch, size, True)
