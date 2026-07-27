"""Loading and preprocessing of benign (legitimate) domains.

The benign set is the top-100,000 domains list from the public
``zer0h/top-1000000-domains`` mirror.  We reduce every domain to its
*second-level label* (SLD) so that benign and DGA samples are represented in
exactly the same way (a single generated/registered label, no TLD).
"""

from __future__ import annotations

import string
import urllib.request
from pathlib import Path
from typing import List, Optional

BENIGN_URL = (
    "https://raw.githubusercontent.com/zer0h/top-1000000-domains/"
    "master/top-100000-domains"
)

# A pragmatic (non-exhaustive) set of multi-label public suffixes so that the
# SLD of e.g. ``bbc.co.uk`` is extracted as ``bbc`` rather than ``co``.
_MULTI_SUFFIXES = frozenset(
    {
        "co.uk", "org.uk", "gov.uk", "ac.uk", "me.uk", "ltd.uk", "plc.uk",
        "co.jp", "ne.jp", "or.jp", "go.jp", "ac.jp",
        "com.cn", "net.cn", "org.cn", "gov.cn", "edu.cn",
        "com.br", "net.br", "org.br", "gov.br",
        "com.au", "net.au", "org.au", "gov.au", "edu.au",
        "com.tr", "com.mx", "com.ar", "com.co", "com.pl", "com.ua",
        "com.tw", "com.hk", "com.sg", "com.my", "com.ph", "com.pk",
        "co.in", "co.id", "co.kr", "co.za", "co.nz", "co.th", "co.il",
        "com.vn", "edu.vn", "gov.vn", "net.vn", "org.vn",
        "com.ru", "org.ru", "net.ru",
    }
)

_VALID = set(string.ascii_lowercase + string.digits + "-")


def extract_sld(domain: str) -> str:
    """Return the registrable second-level label of ``domain``.

    Examples
    --------
    ``google.com`` -> ``google``  |  ``bbc.co.uk`` -> ``bbc``  |
    ``sub.example.org`` -> ``example``
    """
    domain = domain.strip().lower().rstrip(".")
    if not domain:
        return ""
    parts = domain.split(".")
    if len(parts) == 1:
        return parts[0]
    last_two = ".".join(parts[-2:])
    if last_two in _MULTI_SUFFIXES and len(parts) >= 3:
        return parts[-3]
    return parts[-2]


def _download(dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(BENIGN_URL, timeout=120) as resp:
        dest.write_bytes(resp.read())


def load_benign_slds(
    cache_path: Optional[Path] = None,
    limit: Optional[int] = None,
    download: bool = True,
    min_len: int = 3,
    max_len: int = 63,
) -> List[str]:
    """Load benign domains, reduce them to unique SLD labels.

    Parameters
    ----------
    cache_path:
        Where the raw domain list is cached. Defaults to
        ``data/raw/benign_domains.txt`` at the repository root.
    limit:
        Maximum number of unique SLDs to return (``None`` = all).
    download:
        Download the list if the cache is missing.
    """
    if cache_path is None:
        cache_path = (
            Path(__file__).resolve().parents[2] / "data" / "raw" / "benign_domains.txt"
        )
    cache_path = Path(cache_path)
    if not cache_path.exists():
        if not download:
            raise FileNotFoundError(
                f"benign list not found at {cache_path} and download=False"
            )
        _download(cache_path)

    seen: set[str] = set()
    out: List[str] = []
    with cache_path.open(encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            domain = line.strip()
            if not domain:
                continue
            sld = extract_sld(domain)
            if not (min_len <= len(sld) <= max_len):
                continue
            if any(c not in _VALID for c in sld):
                continue
            if sld in seen:
                continue
            seen.add(sld)
            out.append(sld)
            if limit is not None and len(out) >= limit:
                break
    return out
