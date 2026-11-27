#!/usr/bin/env bash
# One command: generate + validate submission.csv
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR/src"
python3 -I predict.py "$@"
