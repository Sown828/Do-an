#!/usr/bin/env bash
# End-to-end pipeline: build data, train the deep models + baseline for both
# the binary (detection) and multiclass (family classification) tasks, and
# evaluate everything.  All artifacts land under runs/.
set -euo pipefail
cd "$(dirname "$0")/.."

EPOCHS=${EPOCHS:-15}
DEVICE_FLAG=${DEVICE_FLAG:---cpu}

echo "==> [1/4] Preparing dataset"
bash scripts/prepare_data.sh

for TASK in binary multiclass; do
    for MODEL in cnn lstm cnn_lstm; do
        echo "==> Training ${TASK}/${MODEL}"
        python3 -m dga_dl.train --task "${TASK}" --model "${MODEL}" \
            --epochs "${EPOCHS}" --out-dir "runs/${TASK}_${MODEL}" ${DEVICE_FLAG}
        echo "==> Evaluating ${TASK}/${MODEL}"
        python3 -m dga_dl.evaluate --checkpoint "runs/${TASK}_${MODEL}/model.pt" \
            --out-dir "runs/${TASK}_${MODEL}/eval" ${DEVICE_FLAG}
    done
    echo "==> Baseline (${TASK})"
    python3 -m dga_dl.baseline --task "${TASK}" --out-dir "runs/baseline/${TASK}"
done

echo "==> Done. See runs/ for checkpoints, metrics and figures."
