import string

import pytest

from dga_dl.data import dga_families as F

_VALID = set(string.ascii_lowercase + string.digits + "-")


@pytest.mark.parametrize("family", F.FAMILIES)
def test_generate_count_and_uniqueness(family):
    labels = F.generate(family, 500, seed=0)
    assert len(labels) == 500
    assert len(set(labels)) == 500  # all unique


@pytest.mark.parametrize("family", F.FAMILIES)
def test_labels_are_valid(family):
    for label in F.generate(family, 200, seed=0):
        assert 3 <= len(label) <= 63
        assert set(label) <= _VALID
        assert label == label.lower()


@pytest.mark.parametrize("family", F.FAMILIES)
def test_determinism(family):
    assert F.generate(family, 100, seed=7) == F.generate(family, 100, seed=7)


def test_registry_and_dictionary_families():
    assert len(F.FAMILIES) == 15
    assert F.DICTIONARY_FAMILIES <= set(F.FAMILIES)


def test_unknown_family_raises():
    with pytest.raises(KeyError):
        F.generate("does-not-exist", 5)


def test_generate_all():
    data = F.generate_all(10, seed=0)
    assert set(data) == set(F.FAMILIES)
    assert all(len(v) == 10 for v in data.values())
