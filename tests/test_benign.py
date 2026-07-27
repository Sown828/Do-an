import pytest

from dga_dl.data.benign import extract_sld


@pytest.mark.parametrize(
    "domain,expected",
    [
        ("google.com", "google"),
        ("www.google.com", "google"),
        ("bbc.co.uk", "bbc"),
        ("sub.example.org", "example"),
        ("vnexpress.net", "vnexpress"),
        ("shop.example.com.vn", "example"),
        ("EXAMPLE.COM", "example"),
        ("trailing.dot.com.", "dot"),
    ],
)
def test_extract_sld(domain, expected):
    assert extract_sld(domain) == expected
