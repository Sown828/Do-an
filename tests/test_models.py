import torch

from dga_dl.features import build_vocab
from dga_dl.models import MODEL_NAMES, build_model


def test_model_names():
    assert set(MODEL_NAMES) == {"cnn", "lstm", "cnn_lstm"}


def _forward(name, num_classes):
    vocab = build_vocab()
    model = build_model(name, vocab.size, num_classes, pad_idx=vocab.pad_idx)
    x = torch.randint(0, vocab.size, (8, 20))
    out = model(x)
    assert out.shape == (8, num_classes)
    assert torch.isfinite(out).all()


def test_forward_binary():
    for name in MODEL_NAMES:
        _forward(name, 2)


def test_forward_multiclass():
    for name in MODEL_NAMES:
        _forward(name, 16)


def test_unknown_model_raises():
    import pytest

    with pytest.raises(KeyError):
        build_model("nope", 40, 2)
