"""اختبارات luna_url_join — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_url_join import (
        absolute_url,
        is_same_origin,
        normalize_url,
        parse_parts,
        url_join,
        url_join_full,
)


def test_parse_parts():
        parts = parse_parts("https://example.com/a/b?q=1#top")
        assert parts["scheme"] == "https"
        assert parts["netloc"] == "example.com"
        assert parts["path"] == "/a/b"
        assert parts["query"] == "q=1"
        assert parts["fragment"] == "top"


def test_parse_relative():
        parts = parse_parts("/only/path")
        assert parts["netloc"] == ""
        assert parts["path"] == "/only/path"


def test_url_join():
        assert url_join("a", "b", "c") == "a/b/c"
        assert url_join("https://x.com/", "api", "v1") == "https://x.com/api/v1"


def test_url_join_full():
        out = url_join_full("https://x.com", "api", query="a=1", fragment="sec")
        assert out == "https://x.com/api?a=1#sec"


def test_normalize_url():
        assert normalize_url("https://x.com/a/../b") == "https://x.com/b"
        assert normalize_url("a/./b") == "a/b"


def test_is_same_origin():
        assert is_same_origin("https://x.com/a", "https://x.com/b") is True
        assert is_same_origin("https://x.com", "http://x.com") is False


def test_absolute_url():
        assert absolute_url("https://x.com/a/b", "c") == "https://x.com/a/c"
        assert absolute_url("https://x.com/a", "/root") == "https://x.com/root"
        assert absolute_url("https://x.com", "https://y.com/z") == "https://y.com/z"
