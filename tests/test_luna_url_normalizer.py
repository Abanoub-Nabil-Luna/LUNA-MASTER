# -*- coding: utf-8 -*-
"""اختبارات مطبّع الروابط — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_url_normalizer.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_url_normalizer", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_scheme_and_host_normalized(mod):
    first = mod.normalize_url("HTTPS://Veio.Example.NET/docs")
    second = mod.normalize_url("https://veio.example.net/docs")
    assert first.canonical == second.canonical == "https://veio.example.net/docs"


def test_default_ports_dropped(mod):
    assert mod.normalize_url("http://x.com:80/a").canonical == "http://x.com/a"
    assert mod.normalize_url("https://x.com:443/a").canonical == "https://x.com/a"


def test_custom_port_kept(mod):
    assert mod.normalize_url("https://x.com:8765/a").canonical == "https://x.com:8765/a"


def test_trailing_slash_removed_except_root(mod):
    assert mod.normalize_url("https://x.com/docs/").canonical == "https://x.com/docs"
    assert mod.normalize_url("https://x.com/").canonical == "https://x.com/"


def test_query_sorted_and_fragment_dropped(mod):
    link = mod.normalize_url("https://x.com/search?b=2&a=1#قسم")
    assert link.canonical == "https://x.com/search?a=1&b=2"
    assert "#" not in link.canonical


def test_equivalence_pairs(mod):
    assert mod.urls_equivalent("http://x.com:80/p/", "http://X.COM/p")
    assert mod.urls_equivalent("https://x.com/p#f", "https://x.com/p")
    assert not mod.urls_equivalent("http://x.com/p", "https://x.com/p")


def test_rejections(mod):
    for bad in ("ftp://x.com/f", "x.com/no-scheme", "https://", "", "   ",
                "https://bad host.com", "https://x..com/"):
        with pytest.raises(mod.UrlError):
            mod.normalize_url(bad)


def test_dedupe_urls(mod):
    report = mod.dedupe_urls([
        "https://x.com/a", "HTTPS://x.com/a/", "https://x.com/b",
    ])
    assert report == {"unique": ["https://x.com/a", "https://x.com/b"], "duplicates": 1, "kept": 2}


def test_dict_shape(mod):
    payload = mod.normalize_url("https://x.com:8443/p?q=1").to_dict()
    assert set(payload) == {"canonical", "scheme", "host", "port", "path", "query"}
    assert payload["port"] == 8443
