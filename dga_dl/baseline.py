"""Classic machine-learning baseline for DGA detection.

Provides a point of comparison for the deep-learning models.  Instead of
learning representations from raw characters, it uses hand-crafted lexical
features (length, Shannon entropy, character-class ratios, n-gram statistics)
fed to a Random Forest.  These features encode the classic intuition that DGA
labels look "random": high entropy, unusual character distributions and rare
n-grams compared to human-registered domains.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
_VOWELS = set("aeiou")


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def hand_features(sld: str) -> List[float]:
    """Compute lexical features for a single SLD."""
    n = len(sld)
    if n == 0:
        return [0.0] * 8
    digits = sum(c.isdigit() for c in sld)
    vowels = sum(c in _VOWELS for c in sld)
    consonants = sum(c.isalpha() and c not in _VOWELS for c in sld)
    hyphens = sld.count("-")
    unique_ratio = len(set(sld)) / n
    # longest consonant run
    max_run, run = 0, 0
    for c in sld:
        if c.isalpha() and c not in _VOWELS:
            run += 1
            max_run = max(max_run, run)
        else:
            run = 0
    return [
        float(n),
        shannon_entropy(sld),
        digits / n,
        vowels / n,
        consonants / n,
        hyphens / n,
        unique_ratio,
        float(max_run),
    ]


def featurize(slds: List[str]) -> np.ndarray:
    return np.array([hand_features(s) for s in slds], dtype=np.float64)


def run_baseline(data_dir: Path, out_dir: Path, task: str = "binary") -> dict:
    from sklearn.ensemble import RandomForestClassifier

    from .utils import binary_metrics, multiclass_metrics

    train = pd.read_csv(data_dir / "train.csv")
    test = pd.read_csv(data_dir / "test.csv")
    train["sld"] = train["sld"].astype(str)
    test["sld"] = test["sld"].astype(str)

    x_train = featurize(train["sld"].tolist())
    x_test = featurize(test["sld"].tolist())

    if task == "binary":
        y_train = train["label"].to_numpy()
        y_test = test["label"].to_numpy()
    else:
        label_map = json.loads((data_dir / "label_map.json").read_text())
        y_train = train["family"].map(label_map).to_numpy()
        y_test = test["family"].map(label_map).to_numpy()

    clf = RandomForestClassifier(
        n_estimators=200, max_depth=None, n_jobs=-1, random_state=42
    )
    clf.fit(x_train, y_train)
    proba = clf.predict_proba(x_test)
    preds = proba.argmax(1)

    if task == "binary":
        metrics = binary_metrics(y_test, preds, proba[:, 1])
    else:
        metrics = multiclass_metrics(y_test, preds)

    out_dir.mkdir(parents=True, exist_ok=True)
    result = {"task": task, "model": "random_forest", "metrics": metrics}
    with (out_dir / "metrics.json").open("w") as fh:
        json.dump(result, fh, indent=2)
    print(f"[baseline/{task}] Random Forest test metrics:")
    for k, v in metrics.items():
        print(f"  {k:16s}: {v:.4f}")
    return result


def main() -> None:
    p = argparse.ArgumentParser(description="Classic ML baseline")
    p.add_argument("--task", choices=["binary", "multiclass"], default="binary")
    p.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data" / "processed")
    p.add_argument("--out-dir", type=Path, default=REPO_ROOT / "runs" / "baseline")
    args = p.parse_args()
    run_baseline(args.data_dir, args.out_dir / args.task, args.task)


if __name__ == "__main__":
    main()
