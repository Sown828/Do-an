"""Shared pytest fixtures.

Builds a tiny, network-free dataset (generated DGA labels + word-based
pseudo-benign labels) so the training/eval pipeline can be tested offline.
"""

import json
import random
from pathlib import Path

import pandas as pd
import pytest

from dga_dl.data import dga_families as F
from dga_dl.data.wordlists import load_wordlist


@pytest.fixture(scope="session")
def tiny_dataset(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("processed")
    rng = random.Random(0)

    words = load_wordlist()
    benign = [words[i] for i in range(200)]
    rows = [(s, 0, "benign") for s in benign]
    for fam in F.FAMILIES:
        for s in F.generate(fam, 60, seed=1):
            rows.append((s, 1, fam))
    rng.shuffle(rows)
    df = pd.DataFrame(rows, columns=["sld", "label", "family"]).drop_duplicates("sld")

    n = len(df)
    n_test = int(n * 0.2)
    n_val = int(n * 0.2)
    df.iloc[n_test + n_val :].to_csv(out / "train.csv", index=False)
    df.iloc[n_test : n_test + n_val].to_csv(out / "val.csv", index=False)
    df.iloc[:n_test].to_csv(out / "test.csv", index=False)

    families = sorted(f for f in df["family"].unique() if f != "benign")
    label_map = {"benign": 0, **{f: i + 1 for i, f in enumerate(families)}}
    (out / "label_map.json").write_text(json.dumps(label_map))
    return out
