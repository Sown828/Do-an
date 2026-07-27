"""Bundled English word list used by the dictionary-based DGA families.

The list (``wordlist.txt`` next to this module) is a 4,000-word sample drawn
from the public-domain ``dwyl/english-words`` corpus, filtered to alphabetic
words of length 4-8.  It ships with the repository so the dataset can be built
fully offline and deterministically.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

_WORDLIST_PATH = Path(__file__).with_name("wordlist.txt")


@lru_cache(maxsize=1)
def load_wordlist() -> List[str]:
    """Load and cache the bundled word list."""
    with _WORDLIST_PATH.open(encoding="utf-8") as fh:
        words = [line.strip().lower() for line in fh if line.strip()]
    return words
