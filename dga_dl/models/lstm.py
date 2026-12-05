"""Character-level (bi)LSTM for DGA detection/classification.

This follows the classic LSTM approach to DGA detection (Woodbridge et al.,
"Predicting Domain Generation Algorithms with Long Short-Term Memory
Networks", 2016): embed characters, run a recurrent network over the sequence,
and classify from a pooled representation of the hidden states.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class CharLSTM(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        num_classes: int,
        pad_idx: int = 0,
        embed_dim: int = 64,
        hidden_dim: int = 128,
        num_layers: int = 1,
        bidirectional: bool = True,
        dropout: float = 0.5,
    ) -> None:
        super().__init__()
        self.pad_idx = pad_idx
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_idx)
        self.lstm = nn.LSTM(
            embed_dim,
            hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=bidirectional,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        out_dim = hidden_dim * (2 if bidirectional else 1)
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(out_dim, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        mask = (x != self.pad_idx).unsqueeze(-1)  # (B, L, 1)
        emb = self.embedding(x)  # (B, L, E)
        out, _ = self.lstm(emb)  # (B, L, H*dir)
        # mean-pool over non-padding positions
        summed = (out * mask).sum(dim=1)
        counts = mask.sum(dim=1).clamp(min=1)
        pooled = summed / counts
        return self.fc(self.dropout(pooled))
