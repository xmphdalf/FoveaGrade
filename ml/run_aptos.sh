#!/usr/bin/env bash
# Train EfficientNet-B0 (baseline) and EfficientNet-B3 on APTOS 2019, then compare them on the
# validation split. Works on a Mac with Apple silicon or on Linux with an NVIDIA GPU.
#
#   ./run_aptos.sh /path/to/aptos2019-blindness-detection
#
# The folder must contain train.csv and train_images/. Finished runs are skipped, so the
# script can be started again after an interruption. The test split is not touched here.
set -euo pipefail

if [[ $# -ne 1 || ! -f "$1/train.csv" || ! -d "$1/train_images" ]]; then
  echo "Usage: $0 <folder with train.csv and train_images/>" >&2
  exit 1
fi
aptos="$(cd "$1" && pwd)"
images="$aptos/train_images"
cd "$(dirname "$0")"

# Keep a Mac awake for as long as this script runs.
if command -v caffeinate >/dev/null; then caffeinate -i -w $$ & fi

if [[ ! -d .venv ]]; then python3 -m venv .venv; fi
source .venv/bin/activate
pip install -q -r requirements.txt

if [[ ! -f data/splits.csv ]]; then
  python prepare_labels.py --format aptos --input "$aptos/train.csv" --output data/labels.csv
  python split_data.py --labels data/labels.csv --images "$images" --output data/splits.csv
fi

for arch in efficientnet_b0 efficientnet_b3; do
  run="models/aptos_$arch"
  if [[ ! -f "$run/model_card.json" ]]; then
    batch=32
    if [[ "$arch" == efficientnet_b3 ]]; then batch=16; fi
    python train.py --arch "$arch" --splits data/splits.csv --images "$images" --out "$run" \
      --dataset-name "APTOS 2019" --batch-size "$batch" --num-workers 4
  fi
  python evaluate.py --split val --model-dir "$run" --splits data/splits.csv \
    --images "$images" --results-dir results/val --num-workers 4
done

echo
echo "Pick the run with the higher validation QWK above, then score it once on the test split:"
echo "  source .venv/bin/activate"
echo "  python evaluate.py --model-dir models/<run> --splits data/splits.csv --images \"$images\""
