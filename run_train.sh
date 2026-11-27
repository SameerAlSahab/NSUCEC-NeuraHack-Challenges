#!/usr/bin/env bash
# Compliant training pipeline (never touches test.csv during vocab fitting, training, or calibration).
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [ $# -ge 1 ]; then
    export SCAMSHIELD_DATA_DIR="$1"
fi
export SCAMSHIELD_MODELS_DIR="${SCAMSHIELD_MODELS_DIR:-$ROOT_DIR/models}"
mkdir -p "$SCAMSHIELD_MODELS_DIR"

cd "$ROOT_DIR/src"
python3 -I prep_vocab.py
python3 -I train_ml.py final
python3 -I calib_eval.py
python3 -I evalsample.py
python3 -I robust_eval.py
python3 -I heldout_eval.py
