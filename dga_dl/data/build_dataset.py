"""Build the labelled DGA / benign dataset and write train/val/test splits.

Output (under ``--out-dir``, default ``data/processed``):

* ``dataset.csv``      -- every sample: columns ``sld,label,family``
* ``train.csv`` / ``val.csv`` / ``test.csv`` -- stratified splits
* ``label_map.json``   -- ``{"family_name": class_id, ...}`` for multiclass

``label`` is the binary target (0 = benign, 1 = DGA).  ``family`` is
``"benign"`` for legitimate domains or the DGA family name otherwise, and is
used as the multiclass target.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd

from . import dga_families as F
from .benign import load_benign_slds

REPO_ROOT = Path(__file__).resolve().parents[2]


def build_records(
    n_benign: int, n_per_family: int, seed: int, download: bool = True
) -> pd.DataFrame:
    """Assemble the full (sld, label, family) table."""
    rng = random.Random(seed)

    benign = load_benign_slds(limit=n_benign, download=download)
    rows: List[Tuple[str, int, str]] = [(s, 0, "benign") for s in benign]

    for family in F.FAMILIES:
        labels = F.generate(family, n_per_family, seed=seed)
        rows.extend((s, 1, family) for s in labels)

    rng.shuffle(rows)
    df = pd.DataFrame(rows, columns=["sld", "label", "family"])
    # A DGA family may coincidentally emit a real benign SLD; drop such
    # duplicates so a single string never carries two labels.
    df = df.drop_duplicates(subset="sld", keep="first").reset_index(drop=True)
    return df


def stratified_split(
    df: pd.DataFrame, val_frac: float, test_frac: float, seed: int
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split ``df`` into train/val/test, stratified by ``family``."""
    rng = random.Random(seed)
    train_idx: List[int] = []
    val_idx: List[int] = []
    test_idx: List[int] = []
    for _, group in df.groupby("family"):
        idx = list(group.index)
        rng.shuffle(idx)
        n = len(idx)
        n_test = int(n * test_frac)
        n_val = int(n * val_frac)
        test_idx += idx[:n_test]
        val_idx += idx[n_test : n_test + n_val]
        train_idx += idx[n_test + n_val :]
    return (
        df.loc[train_idx].sample(frac=1, random_state=seed).reset_index(drop=True),
        df.loc[val_idx].sample(frac=1, random_state=seed).reset_index(drop=True),
        df.loc[test_idx].sample(frac=1, random_state=seed).reset_index(drop=True),
    )


def build_label_map(df: pd.DataFrame) -> Dict[str, int]:
    """Map ``benign`` -> 0, then DGA families in alphabetical order."""
    families = sorted(f for f in df["family"].unique() if f != "benign")
    return {"benign": 0, **{fam: i + 1 for i, fam in enumerate(families)}}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the DGA dataset")
    parser.add_argument("--benign", type=int, default=25000, help="# benign SLDs")
    parser.add_argument(
        "--per-family", type=int, default=2000, help="# labels per DGA family"
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--val-frac", type=float, default=0.15)
    parser.add_argument("--test-frac", type=float, default=0.15)
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data" / "processed")
    parser.add_argument("--no-download", action="store_true")
    args = parser.parse_args()

    df = build_records(
        args.benign, args.per_family, args.seed, download=not args.no_download
    )
    train, val, test = stratified_split(df, args.val_frac, args.test_frac, args.seed)
    label_map = build_label_map(df)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out_dir / "dataset.csv", index=False)
    train.to_csv(args.out_dir / "train.csv", index=False)
    val.to_csv(args.out_dir / "val.csv", index=False)
    test.to_csv(args.out_dir / "test.csv", index=False)
    with (args.out_dir / "label_map.json").open("w") as fh:
        json.dump(label_map, fh, indent=2)

    print(f"Total samples : {len(df):,}")
    print(f"  benign      : {(df['label'] == 0).sum():,}")
    print(f"  DGA         : {(df['label'] == 1).sum():,}")
    print(f"  families    : {df['family'].nunique() - 1}")
    print(f"Split         : train={len(train):,} val={len(val):,} test={len(test):,}")
    print(f"Written to    : {args.out_dir}")


if __name__ == "__main__":
    main()
