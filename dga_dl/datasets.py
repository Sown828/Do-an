"""PyTorch ``Dataset`` for encoded domain labels."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Dataset

from .features import DEFAULT_MAX_LEN, Vocab, build_vocab, encode_batch


class DomainDataset(Dataset):
    """Dataset of encoded SLDs with either a binary or multiclass target.

    Parameters
    ----------
    csv_path:
        Path to a CSV with columns ``sld,label,family``.
    task:
        ``"binary"`` -> target is ``label`` (0/1);
        ``"multiclass"`` -> target is the family class id from ``label_map``.
    label_map:
        Required for the multiclass task: ``{family_name: class_id}``.
    """

    def __init__(
        self,
        csv_path: str | Path,
        task: str = "binary",
        vocab: Optional[Vocab] = None,
        max_len: int = DEFAULT_MAX_LEN,
        label_map: Optional[Dict[str, int]] = None,
    ) -> None:
        if task not in ("binary", "multiclass"):
            raise ValueError(f"unknown task: {task!r}")
        self.task = task
        self.max_len = max_len
        self.vocab = vocab or build_vocab()

        df = pd.read_csv(csv_path)
        df["sld"] = df["sld"].astype(str)
        self.slds = df["sld"].tolist()
        self.families = df["family"].tolist()

        self.inputs = torch.from_numpy(
            encode_batch(self.slds, self.vocab, max_len).copy()
        )

        if task == "binary":
            self.targets = torch.from_numpy(df["label"].to_numpy(dtype=np.int64).copy())
        else:
            if label_map is None:
                raise ValueError("label_map is required for the multiclass task")
            self.label_map = label_map
            ids = df["family"].map(label_map)
            if ids.isna().any():
                missing = sorted(set(df["family"][ids.isna()]))
                raise ValueError(f"families missing from label_map: {missing}")
            self.targets = torch.from_numpy(ids.to_numpy(dtype=np.int64).copy())

    def __len__(self) -> int:
        return len(self.slds)

    def __getitem__(self, idx: int):
        return self.inputs[idx], self.targets[idx]


def load_label_map(path: str | Path) -> Dict[str, int]:
    with open(path) as fh:
        return json.load(fh)


def make_loader(
    dataset: DomainDataset, batch_size: int = 256, shuffle: bool = False
) -> DataLoader:
    return DataLoader(
        dataset, batch_size=batch_size, shuffle=shuffle, num_workers=0, drop_last=False
    )
