"""اختبارات luna_ini_write — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ini_write import (
    dump_ini,
    get_value,
    has_section,
    parse_ini,
    parse_typed,
    remove_key,
    roundtrip_check,
    section_names,
    set_value,
    typed_value,
)


SAMPLE = """
# تعليق عام
app = luna
[server]
host = 127.0.0.1
port = 8080
[auth]
enabled = true
secret = "abc"
"""


def test_parse_ini():
    data = parse_ini(SAMPLE)
    assert data["_"]["app"] == "luna"
    assert data["server"]["host"] == "127.0.0.1"
    assert data["auth"]["secret"] == "abc"


def test_parse_ini_comments_skipped():
    data = parse_ini("; note\n# note2\n[k]\nv = 1")
    assert data["k"] == {"v": "1"}


def test_parse_ini_colon_separator():
    data = parse_ini("[s]\nkey: value")
    assert data["s"]["key"] == "value"


def test_parse_ini_bad_line():
    try:
        parse_ini("[s]\nbadline")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_dump_ini_roundtrip():
    data = parse_ini(SAMPLE)
    rebuilt = dump_ini(data)
    assert roundtrip_check(SAMPLE) is True
    assert parse_ini(rebuilt) == data


def test_get_value():
    data = parse_ini(SAMPLE)
    assert get_value(data, "server", "port") == "8080"
    assert get_value(data, None, "app") == "luna"
    assert get_value(data, "server", "missing", default="d") == "d"


def test_set_value():
    data = parse_ini(SAMPLE)
    updated = set_value(data, "server", "port", 9090)
    assert updated["server"]["port"] == 9090
    assert data["server"]["port"] == "8080"


def test_remove_key():
    data = parse_ini("[s]\na=1\nb=2")
    updated, existed = remove_key(data, "s", "a")
    assert existed is True
    assert "a" not in updated["s"]
    _, existed2 = remove_key(data, "s", "zzz")
    assert existed2 is False


def test_section_names_and_has():
    data = parse_ini(SAMPLE)
    assert set(section_names(data)) == {"server", "auth"}
    assert has_section(data, "server") is True
    assert has_section(data, "_") is False
    assert has_section(data, "nope") is False


def test_typed_value():
    assert typed_value("42") == 42
    assert typed_value("3.5") == 3.5
    assert typed_value("true") is True
    assert typed_value("off") is False
    assert typed_value("hello") == "hello"


def test_parse_typed():
    data = parse_typed(SAMPLE)
    assert data["server"]["port"] == 8080
    assert data["auth"]["enabled"] is True


def test_dump_sorted():
    data = parse_ini("[b]\nx=1\n[b2]\na=2\n[a]\nz=9")
    out = dump_ini(data, sort_keys=True)
    assert out.index("[a]") < out.index("[b]")
