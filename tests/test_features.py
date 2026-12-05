import numpy as np

from dga_dl.features import DEFAULT_MAX_LEN, build_vocab, encode, encode_batch


def test_vocab_special_tokens():
    v = build_vocab()
    assert v.pad_idx == 0
    assert v.unk_idx == 1
    assert v.size == len("abcdefghijklmnopqrstuvwxyz0123456789-") + 2


def test_encode_length_and_padding():
    v = build_vocab()
    arr = encode("abc", v, max_len=10)
    assert arr.shape == (10,)
    assert arr[0] == v.stoi["a"]
    assert (arr[3:] == v.pad_idx).all()


def test_encode_truncates():
    v = build_vocab()
    arr = encode("a" * 100, v, max_len=DEFAULT_MAX_LEN)
    assert arr.shape == (DEFAULT_MAX_LEN,)
    assert (arr == v.stoi["a"]).all()


def test_encode_unknown_char():
    v = build_vocab()
    arr = encode("a_b", v, max_len=5)  # '_' is out of vocab
    assert arr[1] == v.unk_idx


def test_encode_batch_shape():
    v = build_vocab()
    mat = encode_batch(["abc", "de", "fghij"], v, max_len=6)
    assert mat.shape == (3, 6)
    assert mat.dtype == np.int64
