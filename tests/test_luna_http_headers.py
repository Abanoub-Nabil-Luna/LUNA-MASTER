"""اختبارات luna_http_headers — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_http_headers import (
    cacheable,
    canonical_name,
    charset,
    content_type,
    format_headers,
    get_first,
    is_valid_token,
    join_values,
    max_age_seconds,
    parse_cache_control,
    parse_headers,
    parse_link_header,
)


RAW = "content-type: application/json; charset=utf-8\r\nX-Trace: abc\r\nX-Trace: def\r\n"


def test_canonical_name():
    assert canonical_name("content-type") == "Content-Type"
    assert canonical_name("ETAG") == "ETag"
    assert canonical_name("x-custom-thing") == "X-Custom-Thing"


def test_is_valid_token():
    assert is_valid_token("X-Thing") is True
    assert is_valid_token("Bad Header") is False
    assert is_valid_token("") is False


def test_parse_headers():
    headers = parse_headers(RAW)
    assert headers["Content-Type"] == ["application/json; charset=utf-8"]
    assert headers["X-Trace"] == ["abc", "def"]


def test_parse_headers_skips_blank_and_folded():
    headers = parse_headers("A: 1\n\n  folded\nB: 2")
    assert headers["A"] == ["1"]
    assert headers["B"] == ["2"]


def test_format_headers_roundtrip():
    headers = parse_headers(RAW)
    text = format_headers(headers)
    assert "Content-Type: application/json; charset=utf-8" in text
    assert "X-Trace: abc" in text


def test_get_first():
    headers = parse_headers(RAW)
    assert get_first(headers, "X-TRACE") == "abc"
    assert get_first(headers, "Missing", default="d") == "d"


def test_join_values():
    headers = parse_headers(RAW)
    assert join_values(headers, "x-trace") == "abc, def"


def test_parse_cache_control():
    cc = parse_cache_control("max-age=3600, no-cache, must-revalidate")
    assert cc["max-age"] == "3600"
    assert cc["no-cache"] is True
    assert cc["must-revalidate"] is True


def test_cacheable():
    yes = parse_headers("Cache-Control: max-age=60\n_status: 200\n")
    no_store = parse_headers("Cache-Control: no-store\n_status: 200\n")
    private = parse_headers("Cache-Control: private\n_status: 200\n")
    assert cacheable(yes) is True
    assert cacheable(no_store) is False
    assert cacheable(private) is False


def test_max_age():
    headers = parse_headers("Cache-Control: max-age=120")
    assert max_age_seconds(headers) == 120
    empty = parse_headers("Server: x")
    assert max_age_seconds(empty) == 0


def test_content_type_and_charset():
    headers = parse_headers(RAW)
    assert content_type(headers) == "application/json"
    assert charset(headers) == "utf-8"
    assert charset(parse_headers("Server: x")) == "utf-8"


def test_parse_link_header():
    links = parse_link_header('</api?page=2>; rel="next", </api?page=1>; rel="prev"')
    assert links[0]["url"] == "/api?page=2"
    assert links[0]["params"]["rel"] == "next"
    assert links[1]["params"]["rel"] == "prev"
