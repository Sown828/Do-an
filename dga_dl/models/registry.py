"""Model registry: build a model by name."""

from __future__ import annotations

from typing import Any, Dict

import torch.nn as nn

from .cnn import CharCNN
from .cnn_lstm import CNNLSTM
from .lstm import CharLSTM

_MODELS = {
    "cnn": CharCNN,
    "lstm": CharLSTM,
    "cnn_lstm": CNNLSTM,
}

MODEL_NAMES = sorted(_MODELS)


def build_model(name: str, vocab_size: int, num_classes: int, **kwargs: Any) -> nn.Module:
    """Instantiate a model by ``name`` with the given hyper-parameters."""
    if name not in _MODELS:
        raise KeyError(f"unknown model {name!r}; choose from {MODEL_NAMES}")
    return _MODELS[name](vocab_size=vocab_size, num_classes=num_classes, **kwargs)


def model_kwargs_from_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Extract known model hyper-parameters from a config dict (ignore extras)."""
    keys = {
        "embed_dim", "num_filters", "kernel_sizes", "kernel_size",
        "hidden_dim", "num_layers", "bidirectional", "dropout", "pad_idx",
    }
    return {k: v for k, v in cfg.items() if k in keys}
