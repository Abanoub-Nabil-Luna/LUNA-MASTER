"""اختبارات luna_url_params — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_url_params import (
    build_query,
    build_url,
    fragment_of,
    get_param,
    has_param,
    parse_query,
    parse_url,
    percent_decode,
    percent_encode,
    remove_params,
)


def test_percent_encode():
    assert percent_encode("a b") == "a%20b"
    assert percent_encode("أب") != "أب"
    assert percent_encode("safe-._~") == "safe-._~"


def test_percent_decode():
    assert percent_decode("a%20b") == "a b"
    assert percent_decode("a+b") == "a b"


def test_encode_decode_roundtrip():
    samples = ["hello world", "قيمة=عربية", "a/b?c#d"]
    for s in samples:
        assert percent_decode(percent_encode(s)) == s


def test_build_query():
    assert build_query({"a": "1", "b": "x y"}) == "a=1&b=x%20y"
    assert build_query({"b": "2", "a": "1"}, sort=True) == "a=1&b=2"


def test_build_query_list_value():
    out = build_query({"t": ["1", "2"]})
    assert out == "t=1&t=2"


def test_build_url():
    assert build_url("/api", {"p": 1}) == "/api?p=1"
    assert build_url("/api?x=1", {"p": 1}) == "/api?x=1&p=1"
    assert build_url("/api") == "/api"


def test_parse_query():
    out = parse_query("a=1&b=x%20y&a=2")
    assert out["a"] == ["1", "2"]
    assert out["b"] == ["x y"]


def test_parse_url():
    parsed = parse_url("https://ex.com/p/a?q=1#frag")
    assert parsed["scheme"] == "https"
    assert parsed["host"] == "ex.com"
    assert parsed["path"] == "/p/a"
    assert parsed["query"] == "q=1"
    assert parsed["fragment"] == "frag"


def test_parse_url_bad():
    try:
        parse_url(None)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_get_param_and_has():
    url = "/search?q=ai&lang=ar"
    assert get_param(url, "q") == "ai"
    assert get_param(url, "none", default="d") == "d"
    assert has_param(url, "lang") is True
    assert has_param(url, "zzz") is False


def test_remove_params():
    out = remove_params("/x?a=1&b=2&c=3", ["b"])
    assert out == "/x?a=1&c=3"


def test_fragment_of():
    assert fragment_of("/p#top") == "top"
    assert fragment_of("/p") == ""
