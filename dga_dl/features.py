"""Character-level feature extraction for domain labels.

Domains are modelled as sequences of characters.  We use a small fixed
vocabulary (lowercase letters, digits, hyphen) plus two special tokens:
``<pad>`` (index 0) for padding and ``<unk>`` (index 1) for any out-of-vocab
character.  Each SLD is turned into a fixed-length integer vector by encoding
its characters and padding/truncating to ``max_len``.
"""

from __future__ import annotations

import string
from dataclasses import dataclass
from typing import List

import numpy as np

PAD_TOKEN = "<pad>"
UNK_TOKEN = "<unk>"
CHARSET = string.ascii_lowercase + string.digits + "-"
DEFAULT_MAX_LEN = 40


@dataclass(frozen=True)
class Vocab:
    """Immutable character vocabulary."""

    stoi: dict
    itos: List[str]

    @property
    def size(self) -> int:
        return len(self.itos)

    @property
    def pad_idx(self) -> int:
        return self.stoi[PAD_TOKEN]

    @property
    def unk_idx(self) -> int:
        return self.stoi[UNK_TOKEN]


def build_vocab() -> Vocab:
    """Build the fixed character vocabulary."""
    itos = [PAD_TOKEN, UNK_TOKEN] + list(CHARSET)
    stoi = {ch: i for i, ch in enumerate(itos)}
    return Vocab(stoi=stoi, itos=itos)


def encode(sld: str, vocab: Vocab, max_len: int = DEFAULT_MAX_LEN) -> np.ndarray:
    """Encode one SLD into a padded/truncated integer array of length ``max_len``."""
    sld = sld.lower()[:max_len]
    arr = np.full(max_len, vocab.pad_idx, dtype=np.int64)
    for i, ch in enumerate(sld):
        arr[i] = vocab.stoi.get(ch, vocab.unk_idx)
    return arr


def encode_batch(
    slds: List[str], vocab: Vocab, max_len: int = DEFAULT_MAX_LEN
) -> np.ndarray:
    """Encode a list of SLDs into a ``(N, max_len)`` integer matrix."""
    out = np.full((len(slds), max_len), vocab.pad_idx, dtype=np.int64)
    for r, sld in enumerate(slds):
        out[r] = encode(sld, vocab, max_len)
    return out
