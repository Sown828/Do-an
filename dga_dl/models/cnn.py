"""Character-level CNN for DGA detection/classification.

Inspired by the parallel n-gram convolution design popularised for DGA
detection (e.g. the Endgame CNN).  Multiple 1-D convolutions with different
kernel widths act as learnable n-gram detectors; their global-max-pooled
responses are concatenated and passed through a classifier head.
"""

from __future__ import annotations

from typing import Sequence

import torch
import torch.nn as nn


class CharCNN(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        num_classes: int,
        pad_idx: int = 0,
        embed_dim: int = 64,
        num_filters: int = 128,
        kernel_sizes: Sequence[int] = (2, 3, 4, 5),
        dropout: float = 0.5,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_idx)
        self.convs = nn.ModuleList(
            [
                nn.Conv1d(embed_dim, num_filters, kernel_size=k, padding=k // 2)
                for k in kernel_sizes
            ]
        )
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(num_filters * len(kernel_sizes), num_classes)
        self.act = nn.ReLU()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (B, L)
        emb = self.embedding(x).transpose(1, 2)  # (B, E, L)
        feats = []
        for conv in self.convs:
            c = self.act(conv(emb))  # (B, F, L')
            pooled = torch.max(c, dim=2).values  # (B, F)
            feats.append(pooled)
        h = torch.cat(feats, dim=1)
        h = self.dropout(h)
        return self.fc(h)
