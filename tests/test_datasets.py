import torch

from dga_dl.datasets import DomainDataset, load_label_map, make_loader
from dga_dl.features import DEFAULT_MAX_LEN, build_vocab


def test_binary_dataset(tiny_dataset):
    ds = DomainDataset(tiny_dataset / "train.csv", task="binary")
    x, y = ds[0]
    assert x.shape == (DEFAULT_MAX_LEN,)
    assert x.dtype == torch.int64
    assert int(y) in (0, 1)
    assert len(ds) > 0


def test_multiclass_dataset(tiny_dataset):
    label_map = load_label_map(tiny_dataset / "label_map.json")
    ds = DomainDataset(
        tiny_dataset / "train.csv", task="multiclass", label_map=label_map
    )
    _, y = ds[0]
    assert 0 <= int(y) < len(label_map)


def test_multiclass_requires_label_map(tiny_dataset):
    import pytest

    with pytest.raises(ValueError):
        DomainDataset(tiny_dataset / "train.csv", task="multiclass")


def test_loader_batches(tiny_dataset):
    ds = DomainDataset(tiny_dataset / "train.csv", task="binary")
    loader = make_loader(ds, batch_size=16, shuffle=True)
    x, y = next(iter(loader))
    assert x.shape[0] <= 16
    assert x.shape[1] == DEFAULT_MAX_LEN
