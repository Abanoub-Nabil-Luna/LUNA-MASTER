"""اختبارات luna_url_encode — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_url_encode import (
    build_query,
    parse_query,
    quote,
    quote_plus,
    unquote,
    unquote_plus,
    url_encode_arabic,
)


def test_quote_unreserved():
    assert quote("abc-_.~") == "abc-_.~"


def test_quote_space():
    assert quote("a b") == "a%20b"


def test_quote_arabic():
    out = quote("لا")
    assert out == "%D9%84%D8%A7"


def test_unquote_roundtrip():
    for text in ("hello world", "لا إله", "a=b&c"):
        assert unquote(quote(text)) == text


def test_unquote_bad_percent():
    assert unquote("100%") == "100%"


def test_quote_plus():
    assert quote_plus("a b") == "a+b"


def test_unquote_plus():
    assert unquote_plus("a+b") == "a b"


def test_build_query():
    out = build_query([("q", "بحر"), ("page", 2)])
    assert out == "q=%D8%A8%D8%AD%D8%B1&page=2"


def test_parse_query_roundtrip():
    params = [("q", "بحر"), ("page", "2"), ("flag", "")]
    assert parse_query(build_query(params)) == params


def test_parse_query_empty():
    assert parse_query("") == []
    assert parse_query("?") == []


def test_url_encode_arabic():
    assert url_encode_arabic("ع") == "%D8%B9"
