"""اختبارات luna_toml_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_toml_lite import get_toml, parse_toml

SAMPLE = """
# إعداد عام
title = "LUNA"
count = 42
big = 1_000
ratio = 3.75
enabled = true
off = false
hexv = 0x1f

[server]
host = "127.0.0.1"
port = 8080
tags = ["web", "api"]
matrix = [[1, 2], [3, 4]]
note = 'single # not comment'

[server.tls]
enabled = true

[[books]]
title = "One"
year = 2001

[[books]]
title = "Two"
year = 2002
"""


def test_scalars():
    data = parse_toml(SAMPLE)
    assert data["title"] == "LUNA"
    assert data["count"] == 42
    assert data["big"] == 1000
    assert data["ratio"] == 3.75
    assert data["enabled"] is True
    assert data["off"] is False
    assert data["hexv"] == 31


def test_section_and_nested():
    data = parse_toml(SAMPLE)
    assert data["server"]["host"] == "127.0.0.1"
    assert data["server"]["port"] == 8080
    assert data["server"]["tls"]["enabled"] is True


def test_arrays_and_nested_arrays():
    data = parse_toml(SAMPLE)
    assert data["server"]["tags"] == ["web", "api"]
    assert data["server"]["matrix"] == [[1, 2], [3, 4]]


def test_hash_inside_quotes_kept():
    data = parse_toml(SAMPLE)
    assert data["server"]["note"] == "single # not comment"


def test_trailing_comment_stripped():
    data = parse_toml('a = 1 # تعليق\nb = "x # y"\n')
    assert data["a"] == 1
    assert data["b"] == "x # y"


def test_array_of_tables():
    data = parse_toml(SAMPLE)
    assert data["books"][0]["title"] == "One"
    assert data["books"][1]["year"] == 2002
    assert len(data["books"]) == 2


def test_empty_and_comments_only():
    assert parse_toml("") == {}
    assert parse_toml("# فقط تعليق\n\n; لا يوجد INI هنا\n") == {}


def test_malformed_lines_skipped():
    data = parse_toml("no equals sign\nok = 1\n")
    assert data == {"ok": 1}


def test_get_toml_paths():
    data = parse_toml(SAMPLE)
    assert get_toml(data, "server.port") == 8080
    assert get_toml(data, "server.tls.enabled") is True
    assert get_toml(data, "missing.path", "dflt") == "dflt"
    assert get_toml(data, "books[0]") is None


def test_dates_kept_as_text():
    data = parse_toml('when = 2026-01-15\n')
    assert data["when"] == "2026-01-15"


def test_quoted_keys():
    data = parse_toml('"key with space" = 1\n')
    assert data["key with space"] == 1
