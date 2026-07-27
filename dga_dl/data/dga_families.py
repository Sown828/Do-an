"""Clean-room reimplementations of Domain Generation Algorithms (DGA).

Each generator produces the *second-level label* (SLD) of a domain, i.e. the
algorithmically generated string **without** the top-level domain (TLD).  We
deliberately drop the TLD because in this project the deep-learning models are
trained on the generated label only.  Keeping the TLD would let a classifier
take a trivial shortcut (e.g. "``.ddns.net`` => corebot") instead of learning
the character-generation pattern, which is what we actually want to study.

The algorithms below are faithful, cleaned-up reimplementations based on the
public reverse-engineering work of Johannes Bader
(https://github.com/baderj/domain_generation_algorithms and
https://johannesbader.ch) and the corresponding malware analyses.  They are
included for **defensive research and educational purposes only**: to build a
reproducible, labelled dataset for training a DGA detector/classifier.

Every family is exposed as a Python generator ``stream(seed)`` yielding an
unbounded sequence of labels.  :func:`generate` collects the requested number of
*unique* labels for a family.
"""

from __future__ import annotations

import hashlib
import string
from datetime import date, timedelta
from typing import Callable, Dict, Iterator, List

from .wordlists import load_wordlist

# Base date used to drive time-seeded families deterministically.
_BASE_DATE = date(2021, 1, 1)
_ALPHABET = string.ascii_lowercase
_ALPHANUM = string.ascii_lowercase + string.digits


def _u32(x: int) -> int:
    return x & 0xFFFFFFFF


def _u64(x: int) -> int:
    return x & 0xFFFFFFFFFFFFFFFF


# --------------------------------------------------------------------------- #
# Arithmetic / hash / PRNG based families (labels look random)                #
# --------------------------------------------------------------------------- #
def _stream_corebot(seed: int) -> Iterator[str]:
    """Corebot: linear congruential generator, variable length label."""
    charset = _ALPHABET + string.digits
    r = _u32(0x1DBA8930 + seed)
    day = 0
    while True:
        day += 1
        r = _u32(r + 2021 + ((1 << 16) + (((day % 12) + 1) << 8) | ((day % 28) + 1)))
        for _ in range(40):
            r = _u32(1664525 * r + 1013904223)
            length = 12 + r % 12
            label = []
            for _ in range(length):
                r = _u32(1664525 * r + 1013904223)
                label.append(charset[r % len(charset)])
            yield "".join(label)


def _stream_dircrypt(seed: int) -> Iterator[str]:
    """Dircrypt: Park-Miller LCG, 8..20 lowercase letters."""
    s = _u32(0xD5FEFB + seed * 2654435761)

    def rand_mod(mod: int) -> int:
        nonlocal s
        s = _u32(16807 * (s % 127773) - 2836 * (s // 127773))
        return s % mod

    while True:
        length = rand_mod(13) + 8
        yield "".join(chr(ord("a") + rand_mod(26)) for _ in range(length))


def _stream_ramdo(seed: int) -> Iterator[str]:
    """Ramdo: fixed 16-character lowercase labels."""
    nr = 0
    base_seed = 0xD5FFF + seed
    while True:
        nr += 1
        s = 2 * base_seed * (nr + 1)
        r = s ^ (26 * base_seed * nr)
        label = []
        for i in range(16):
            r &= 0xFFFFFFFF
            label.append(chr(r % 26 + ord("a")))
            r += r ^ (s * i ** 2 * 26)
        yield "".join(label)


def _stream_simda(seed: int) -> Iterator[str]:
    """Simda: alternating consonant/vowel labels (pronounceable-ish)."""
    consonants = "qwrtpsdfghjklzxcvbnm"
    vowels = "eyuioa"
    base = _u32(0x45AE94B2 + seed * 40503)
    step = 7 + (seed % 23)
    while True:
        base = _u32(base + step * 2654435761)
        length = 7 + (base % 9)
        label = []
        for i in range(length):
            index = base // (3 + 2 * i)
            if i % 2 == 0:
                label.append(consonants[index % len(consonants)])
            else:
                label.append(vowels[index % len(vowels)])
        yield "".join(label)


def _stream_murofet(seed: int) -> Iterator[str]:
    """Murofet / Gameover-Zeus style: MD5 nibble folding."""
    key = 0xD6D7A4BE ^ (seed * 2654435761 & 0xFFFFFFFF)
    day = 0
    while True:
        day += 1
        d = _BASE_DATE + timedelta(days=day)
        for index in range(1020):
            s = [0] * 8
            s[0] = ((d.year & 0xFF) + 0x30) & 0xFF
            s[1] = d.month & 0xFF
            s[2] = d.day & 0xFF
            s[3] = 0
            r = index & 0xFFFFFFFE
            for i in range(4):
                s[4 + i] = r & 0xFF
                r >>= 8
            seed_str = "".join(
                chr(s[i] ^ ((key >> (8 * (i % 4))) & 0xFF)) for i in range(8)
            )
            md5 = hashlib.md5(seed_str.encode("latin1")).digest()
            label = ""
            for m in md5:
                tmp = (m & 0xF) + (m >> 4) + ord("a")
                if tmp <= ord("z"):
                    label += chr(tmp)
            if len(label) >= 6:
                yield label


def _stream_necurs(seed: int) -> Iterator[str]:
    """Necurs: custom 64-bit PRNG, 7..21 lowercase letters."""

    def pseudo_random(value: int) -> int:
        loops = (value & 0x7F) + 21
        for index in range(loops):
            value += ((value * 7) ^ (value << 15)) + 8 * index - (value >> 5)
            value = _u64(value)
        return value

    magic = 9 + (seed % 97)
    day = 0
    while True:
        day += 1
        d = _BASE_DATE + timedelta(days=day)
        n = pseudo_random(d.year)
        n = pseudo_random(n + d.month + 43690)
        n = pseudo_random(n + (d.day >> 2))
        for sequence_nr in range(1024):
            m = pseudo_random(n + sequence_nr)
            m = pseudo_random(m + magic)
            domain_length = (m % 15) + 7
            label = ""
            for i in range(domain_length):
                m = pseudo_random(m + i)
                label += chr((m % 25) + ord("a"))
                m += 0xABBEDF
                m = pseudo_random(m)
            yield label


class _MT19937:
    """Reference Mersenne-Twister (used by qakbot's DGA)."""

    def __init__(self, seed: int) -> None:
        self.index = 624
        self.mt = [0] * 624
        self.mt[0] = _u32(seed)
        for i in range(1, 624):
            self.mt[i] = _u32(1812433253 * (self.mt[i - 1] ^ self.mt[i - 1] >> 30) + i)

    def _twist(self) -> None:
        for i in range(624):
            y = _u32((self.mt[i] & 0x80000000) + (self.mt[(i + 1) % 624] & 0x7FFFFFFF))
            self.mt[i] = self.mt[(i + 397) % 624] ^ y >> 1
            if y % 2 != 0:
                self.mt[i] ^= 0x9908B0DF
        self.index = 0

    def extract_number(self) -> int:
        if self.index >= 624:
            self._twist()
        y = self.mt[self.index]
        y ^= y >> 11
        y ^= y << 7 & 2636928640
        y ^= y << 15 & 4022730752
        y ^= y >> 18
        self.index += 1
        return _u32(y)

    def rand_int(self, lower: int, upper: int) -> int:
        r = self.extract_number() & 0xFFFFFFF
        return int(lower + float(r) / (2 ** 28) * (upper - lower + 1))


def _stream_qakbot(seed: int) -> Iterator[str]:
    """Qakbot: Mersenne-Twister driven, 8..24 lowercase letters."""
    counter = seed
    while True:
        counter += 1
        mt = _MT19937(_u32(0x54104610 + counter * 2654435761))
        for _ in range(256):
            length = mt.rand_int(8, 24)
            yield "".join(chr(mt.rand_int(0, 25) + ord("a")) for _ in range(length))


def _stream_chinad(seed: int) -> Iterator[str]:
    """Chinad: SHA-1 derived alphanumeric label of length 16."""
    day = 0
    while True:
        day += 1
        d = _BASE_DATE + timedelta(days=day)
        for nr in range(256):
            data = (
                chr(d.year % 100)
                + chr(d.month)
                + chr(d.day)
                + chr((nr + seed) & 0xFF)
                + 12 * "\x00"
            )
            h = hashlib.sha1(data.encode("latin1")).digest()
            h = "".join(map(chr, h))
            h_le = []
            for i in range(5):
                for j in range(4):
                    h_le.append(h[i * 4 + (3 - j)])
            label = ""
            for r in h_le[:16]:
                label += _ALPHANUM[(ord(r) & 0xFF) % len(_ALPHANUM)]
            yield label


def _stream_banjori(seed: int) -> Iterator[str]:
    """Banjori: iterative transformation of a long seed label."""

    def to_lower(s: int) -> int:
        return ord("a") + ((s - ord("a")) % 26)

    def next_label(label: str) -> str:
        dl = [ord(x) for x in label]
        dl[0] = to_lower(dl[0] + dl[3])
        dl[1] = to_lower(dl[0] + 2 * dl[1])
        dl[2] = to_lower(dl[0] + dl[2] - 1)
        dl[3] = to_lower(dl[1] + dl[2] + dl[3])
        return "".join(chr(x) for x in dl)

    seeds = [
        "earnestnessbiophysicalohax",
        "instinctivelymarvelousohax",
        "unquestionablediscretionax",
        "supernaturalconsciousnessx",
    ]
    label = seeds[seed % len(seeds)]
    while True:
        yield label
        label = next_label(label)


def _stream_ranbyus(seed: int) -> Iterator[str]:
    """Ranbyus: PCG-style 64-bit generator, 8..24 lowercase letters."""

    def pcg(r: int) -> int:
        alpha = 0x5851F42D4C957F2D
        inc = 0x14057B7EF767814F
        return _u64(alpha * r + inc)

    x = _u64(0x0F0D5BFA ^ (seed * 6364136223846793005))
    while True:
        x = pcg(x)
        length = 8 + ((x >> 8) % 17)
        label = []
        for _ in range(length):
            x = pcg(x)
            label.append(chr((x >> 33) % 26 + ord("a")))
        yield "".join(label)


def _stream_proslikefan(seed: int) -> Iterator[str]:
    """Proslikefan: rolling string-hash, short 6..12 letter labels."""

    def hash_string(s: str) -> int:
        h = 0
        for c in s:
            h = _u32((h << 5) - h + ord(c))
            if h >= 0x80000000:
                h -= 0x100000000
        return h

    magic = f"prospect{seed}"
    day = 0
    while True:
        day += 1
        d = _BASE_DATE + timedelta(days=day)
        for i in range(120):
            seed_string = ".".join(str(s) for s in [magic, d.month, d.day, d.year, i])
            r = abs(hash_string(seed_string)) + i
            label = ""
            k = 0
            while k < r % 7 + 6:
                r = abs(hash_string(label + str(r)))
                label += chr(r % 26 + ord("a"))
                k += 1
            yield label


def _stream_tinba(seed: int) -> Iterator[str]:
    """Tinba / TinyBanker: byte mutation of a base label, 12 letters."""
    key_pool = [
        "oGkS3w3sGGOGG7oc",
        "jc74FlUna852Ji9o",
        "yqokqFC2TPBFfJcG",
        "j193HsnW72Yqns7u",
    ]
    base_pool = ["ssrgwnrmgrxesdown", "blackfreeqazyiott", "watchthisnowzzabc"]
    key = key_pool[seed % len(key_pool)]
    label = base_pool[seed % len(base_pool)]
    seed_bytes = [ord(s) for s in key] + [0] * (17 - len(key))
    while True:
        domain_l = [ord(c) for c in label]
        # pad label to at least 13 chars so indexing is safe
        while len(domain_l) < 13:
            domain_l.append(ord("a"))
        seed_sum = sum(seed_bytes[:16])
        new_label = []
        tmp = seed_bytes[15] & 0xFF
        for i in range(12):
            while True:
                tmp += domain_l[i]
                tmp ^= seed_sum & 0xFF
                tmp += domain_l[i + 1]
                tmp &= 0xFF
                if 0x61 < tmp < 0x7A:
                    new_label.append(tmp)
                    break
                seed_sum += 1
        label = "".join(chr(x) for x in new_label)
        yield label


# --------------------------------------------------------------------------- #
# Dictionary based families (labels concatenate real words -> look benign)    #
# --------------------------------------------------------------------------- #
def _stream_suppobox(seed: int) -> Iterator[str]:
    """Suppobox: concatenation of two dictionary words."""
    words = load_wordlist()
    n = len(words)
    s = _u32(0x13377 + seed * 2654435761) >> 9
    while True:
        s = _u32(s + 1)
        i1 = _u32(s * 2654435761) % n
        i2 = _u32(s * 40503 + 0x9E3779B1) % n
        yield words[i1] + words[i2]


def _stream_matsnu(seed: int) -> Iterator[str]:
    """Matsnu: verb+noun style concatenation of dictionary words."""
    words = load_wordlist()
    n = len(words)
    r = _u32(0xABCD ^ (seed * 2246822519))
    while True:
        parts = []
        total = 0
        nparts = 2 + (r % 2)
        for _ in range(nparts):
            r = _u32(1103515245 * r + 12345)
            w = words[r % n]
            if total + len(w) > 24:
                break
            parts.append(w)
            total += len(w)
        if parts:
            yield "".join(parts)


def _stream_gozi(seed: int) -> Iterator[str]:
    """Gozi: concatenation of (possibly truncated) dictionary words."""
    words = load_wordlist()
    n = len(words)

    class Rand:
        def __init__(self, s: int) -> None:
            self.r = _u32(s)

        def rand(self) -> int:
            self.r = _u32(1664525 * self.r + 1013904223)
            return self.r

    days = 0
    while True:
        days += 1
        rnd = Rand(_u32((1 << 16) + days + seed))
        for _ in range(12):
            rnd.rand()
            v = rnd.rand()
            length = v % 12 + 12
            label = ""
            while len(label) < length:
                w = words[rnd.rand() % n]
                ln = len(w)
                if not rnd.rand() % 3:
                    ln >>= 1
                if len(label) + ln <= 24:
                    label += w[:ln]
                if ln == 0:
                    break
            if label:
                yield label


# --------------------------------------------------------------------------- #
# Registry & public API                                                       #
# --------------------------------------------------------------------------- #
STREAMS: Dict[str, Callable[[int], Iterator[str]]] = {
    "banjori": _stream_banjori,
    "chinad": _stream_chinad,
    "corebot": _stream_corebot,
    "dircrypt": _stream_dircrypt,
    "gozi": _stream_gozi,
    "matsnu": _stream_matsnu,
    "murofet": _stream_murofet,
    "necurs": _stream_necurs,
    "proslikefan": _stream_proslikefan,
    "qakbot": _stream_qakbot,
    "ramdo": _stream_ramdo,
    "ranbyus": _stream_ranbyus,
    "simda": _stream_simda,
    "suppobox": _stream_suppobox,
    "tinba": _stream_tinba,
}

# Families whose labels are built from dictionary words (harder to detect).
DICTIONARY_FAMILIES = frozenset({"suppobox", "matsnu", "gozi"})

FAMILIES: List[str] = sorted(STREAMS)


def _clean(label: str) -> str:
    """Keep only valid domain-label characters."""
    label = label.lower().strip(".-")
    return "".join(c for c in label if c in _ALPHANUM + "-")


def generate(family: str, n: int, seed: int = 0, max_len: int = 63) -> List[str]:
    """Return ``n`` unique SLD labels for ``family`` (deterministic given seed)."""
    if family not in STREAMS:
        raise KeyError(f"unknown DGA family: {family!r}")
    stream = STREAMS[family](seed)
    seen: set[str] = set()
    out: List[str] = []
    guard = 0
    limit = n * 500 + 100000
    for label in stream:
        guard += 1
        if guard > limit:
            break
        label = _clean(label)
        if not (3 <= len(label) <= max_len):
            continue
        if label in seen:
            continue
        seen.add(label)
        out.append(label)
        if len(out) >= n:
            break
    return out


def generate_all(n_per_family: int, seed: int = 0) -> Dict[str, List[str]]:
    """Generate ``n_per_family`` labels for every registered family."""
    return {fam: generate(fam, n_per_family, seed=seed) for fam in FAMILIES}
