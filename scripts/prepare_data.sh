#!/usr/bin/env bash
# Build the labelled DGA / benign dataset (downloads the benign list once).
set -euo pipefail
cd "$(dirname "$0")/.."

BENIGN=${BENIGN:-25000}
PER_FAMILY=${PER_FAMILY:-2000}

python3 -m dga_dl.data.build_dataset \
    --benign "${BENIGN}" \
    --per-family "${PER_FAMILY}" \
    --out-dir data/processed
