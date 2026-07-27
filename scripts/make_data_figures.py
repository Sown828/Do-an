"""Generate dataset-analysis figures used in the report."""

from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
FIG = REPO_ROOT / "reports" / "figures"
_VOWELS = set("aeiou")


def entropy(s: str) -> float:
    if not s:
        return 0.0
    c = Counter(s)
    n = len(s)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(REPO_ROOT / "data" / "processed" / "dataset.csv")
    df["sld"] = df["sld"].astype(str)
    df["len"] = df["sld"].str.len()
    df["entropy"] = df["sld"].map(entropy)

    # 1) class distribution
    counts = df["family"].value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.barh(counts.index, counts.values, color="#4c72b0")
    ax.set_title("Phân bố số lượng mẫu theo lớp")
    ax.set_xlabel("Số lượng mẫu")
    fig.tight_layout()
    fig.savefig(FIG / "class_distribution.png", dpi=150)
    plt.close(fig)

    # 2) length distribution benign vs dga
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bins = range(0, 42)
    ax.hist(df[df.label == 0]["len"], bins=bins, alpha=0.6, density=True,
            label="benign", color="#55a868")
    ax.hist(df[df.label == 1]["len"], bins=bins, alpha=0.6, density=True,
            label="DGA", color="#c44e52")
    ax.set_title("Phân bố độ dài nhãn (SLD): benign vs DGA")
    ax.set_xlabel("Độ dài (ký tự)")
    ax.set_ylabel("Mật độ")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "length_distribution.png", dpi=150)
    plt.close(fig)

    # 3) entropy distribution benign vs dga
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.hist(df[df.label == 0]["entropy"], bins=40, alpha=0.6, density=True,
            label="benign", color="#55a868")
    ax.hist(df[df.label == 1]["entropy"], bins=40, alpha=0.6, density=True,
            label="DGA", color="#c44e52")
    ax.set_title("Phân bố entropy Shannon: benign vs DGA")
    ax.set_xlabel("Entropy (bits/ký tự)")
    ax.set_ylabel("Mật độ")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "entropy_distribution.png", dpi=150)
    plt.close(fig)

    print(f"Figures written to {FIG}")
    for p in sorted(FIG.glob("*.png")):
        print(" ", p.name)


if __name__ == "__main__":
    main()
