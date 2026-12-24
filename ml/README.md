# ml

Training and evaluation for the FoveaGrade model. The design behind it (preprocessing,
loss, splitting, Grad-CAM) is explained in [docs/ai-pipeline.md](../docs/ai-pipeline.md).
This file is the how-to.

## Files

| File | What it does |
| --- | --- |
| `prepare_labels.py` | converts a dataset's label file into the format the scripts use: `image,label,patient_id` |
| `split_data.py` | removes duplicate images, makes the fixed train/validation/test split and prints the class counts |
| `train.py` | fine-tunes EfficientNet-B3 (or B0) and saves `best.pt`, `model_card.json`, `history.csv` |
| `evaluate.py` | scores the model on the test split; writes `results/<run>/` |
| `run_aptos.sh` | trains B0 and B3 on APTOS 2019 and compares them on the validation split |
| `make_sample_data.py` | draws a tiny fake dataset so you can check the scripts run |
| `notebooks/train_on_kaggle.ipynb` | the full run on a free Kaggle GPU |
| `foveagrade_ml/` | code shared by the scripts |
| `DATASET_CARD.md` | the data behind the current model; update it when you train on something else |

## Set up

```bash
cd ml
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Check that everything runs (CPU, about a minute)

```bash
python make_sample_data.py --out data/sample
python split_data.py --labels data/sample/labels.csv --images data/sample/images --output data/sample/splits.csv
python train.py --splits data/sample/splits.csv --images data/sample/images --out models/practice \
    --epochs 2 --no-pretrained --num-workers 0
python evaluate.py --model-dir models/practice --splits data/sample/splits.csv \
    --images data/sample/images --num-workers 0
python -m pytest tests
```

The sample images are coloured circles with dots. The resulting numbers mean nothing and must
not be quoted anywhere.

## Training for real

Training on a CPU takes far too long for a real dataset, so use a GPU. The easiest free option
is Kaggle: upload this folder as a Kaggle dataset, open `notebooks/train_on_kaggle.ipynb`,
switch the accelerator to GPU and run the cells in order.

A good starting dataset is APTOS 2019 Blindness Detection on Kaggle: about 3,700 fundus
images graded 0-4. You have to join that Kaggle competition before its data can be used. It
has no patient ids, so the split cannot keep a patient's two eyes together; note that in
`DATASET_CARD.md`. EyePACS (Kaggle Diabetic Retinopathy Detection, 2015) is much larger and
does have patient ids, which `split_data.py` uses.

### On a Mac with Apple silicon, or your own NVIDIA GPU

Join the [APTOS 2019 competition](https://www.kaggle.com/c/aptos2019-blindness-detection),
download its data (several GB), unzip it, then run:

```bash
./run_aptos.sh /path/to/aptos2019-blindness-detection
```

It installs the requirements, trains EfficientNet-B0 as a baseline and EfficientNet-B3, and
prints both validation scores. PyTorch uses the Mac's GPU automatically; the first line of
each run says `Device mps`. A finished run is skipped when the script is started again.

The same steps one by one:

```bash
python prepare_labels.py --format aptos --input data/aptos/train.csv --output data/labels.csv
python split_data.py --labels data/labels.csv --images data/aptos/train_images --output data/splits.csv
python train.py --splits data/splits.csv --images data/aptos/train_images --out models/run1 \
    --version 1.0.0 --dataset-name "APTOS 2019"
python evaluate.py --model-dir models/run1 --splits data/splits.csv --images data/aptos/train_images
```

Run `evaluate.py` on the test split once, at the end. If you keep adjusting the model after
looking at test results, the test set stops being unseen data.

## Useful options

| Option | Default | Notes |
| --- | --- | --- |
| `--arch` | efficientnet_b3 | or `efficientnet_b0`, smaller and faster |
| `--no-crop` | off | keeps the black border around the retina |
| `--epochs` | 15 | early stopping usually ends sooner |
| `--freeze-epochs` | 2 | epochs that train only the new head |
| `--batch-size` | 32 | lower it if the GPU runs out of memory |
| `--lr` | 3e-4 | |
| `--patience` | 4 | epochs without validation improvement before stopping |
| `--no-class-weights` | off | turns off loss weighting for rare grades |
| `--dataset-name` | | written into `model_card.json` |

## After training

Copy `models/run1/best.pt` and `models/run1/model_card.json` to the machine running the
backend and follow "Using a trained model" in [docs/setup.md](../docs/setup.md).

`data/` and `models/` are ignored by git because they are too large. Commit `results/run1/`
(metrics and confusion matrix, not `predictions.csv`, because the APTOS rules do not allow
sharing its labels) and the filled-in `DATASET_CARD.md`, so the results can be traced back to
the data they came from.
