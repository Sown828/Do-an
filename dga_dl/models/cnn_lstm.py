"""Hybrid CNN-BiLSTM model for DGA detection/classification.

A 1-D convolution first extracts local n-gram features and (optionally)
downsamples the sequence; a bidirectional LSTM then models longer-range
dependencies over those features.  This combines the CNN's strength at local
pattern extraction with the LSTM's sequential modelling.
"""

from __future__ import annotations

import torch
import torch.nn as nn


class CNNLSTM(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        num_classes: int,
        pad_idx: int = 0,
        embed_dim: int = 64,
        num_filters: int = 128,
        kernel_size: int = 3,
        hidden_dim: int = 128,
        bidirectional: bool = True,
        dropout: float = 0.5,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_idx)
        self.conv = nn.Conv1d(
            embed_dim, num_filters, kernel_size=kernel_size, padding=kernel_size // 2
        )
        self.act = nn.ReLU()
        self.lstm = nn.LSTM(
            num_filters,
            hidden_dim,
            batch_first=True,
            bidirectional=bidirectional,
        )
        out_dim = hidden_dim * (2 if bidirectional else 1)
        self.dropout = nn.Dropout(dropout)
        self.fc = nn.Linear(out_dim, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        emb = self.embedding(x).transpose(1, 2)  # (B, E, L)
        c = self.act(self.conv(emb)).transpose(1, 2)  # (B, L, F)
        out, _ = self.lstm(c)  # (B, L, H*dir)
        pooled = torch.max(out, dim=1).values  # (B, H*dir)
        return self.fc(self.dropout(pooled))
