"""اختبارات luna_ini_parser — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ini_parser import (
    dump_ini,
    get_bool,
    get_float,
    get_int,
    get_list,
    get_value,
    has_section,
    parse_ini,
    sections,
)

SAMPLE = """
; تعليق عام
root = /var/luna

[server]
host = 127.0.0.1
port = 8080
debug = on
tags = a, b , c

[logging]
level = INFO
path = logs/app.log
"""


def test_basic_sections():
    data = parse_ini(SAMPLE)
    assert sections(data) == ["server", "logging"]
    assert get_value(data, "server", "host") == "127.0.0.1"
    assert get_value(data, "logging", "level") == "INFO"


def test_default_section_before_any_header():
    data = parse_ini(SAMPLE)
    assert get_value(data, "", "root") == "/var/luna"
    assert has_section(data, "") is True


def test_comments_ignored():
    data = parse_ini("# علوي\n[svc]\n; داخلي\nkey = v\n")
    assert data == {"": {}, "svc": {"key": "v"}}


def test_quoted_values_unquoted():
    data = parse_ini('[sec]\na = "quoted"\nb = \'single\'\nc = plain\n')
    assert data["sec"]["a"] == "quoted"
    assert data["sec"]["b"] == "single"
    assert data["sec"]["c"] == "plain"


def test_multiline_continuation():
    text = "[sec]\nscript = python app.py\n    --flag\n    --verbose\n"
    data = parse_ini(text)
    assert data["sec"]["script"] == "python app.py\n--flag\n--verbose"


def test_typed_getters():
    data = parse_ini(SAMPLE)
    assert get_int(data, "server", "port") == 8080
    assert get_bool(data, "server", "debug") is True
    assert get_list(data, "server", "tags") == ["a", "b", "c"]
    assert get_float(data, "server", "missing", 1.5) == 1.5


def test_int_hex_and_invalid():
    data = parse_ini("[m]\nhex = 0x1f\nbad = xyz\n")
    assert get_int(data, "m", "hex") == 31
    assert get_int(data, "m", "bad", -1) == -1


def test_missing_section_returns_default():
    data = parse_ini("[a]\nx = 1\n")
    assert get_value(data, "nope", "x", "dflt") == "dflt"
    assert get_int(data, "nope", "x", 9) == 9


def test_duplicate_sections_merge():
    text = "[s]\na = 1\n[s]\nb = 2\n"
    data = parse_ini(text)
    assert data["s"] == {"a": "1", "b": "2"}


def test_lines_without_equals_ignored():
    text = "[s]\njusttext\nkey = v\n"
    data = parse_ini(text)
    assert data["s"] == {"key": "v"}


def test_empty_text():
    data = parse_ini("")
    assert data == {"": {}}
    assert sections(data) == []


def test_dump_round_trip():
    data = parse_ini(SAMPLE)
    again = parse_ini(dump_ini(data))
    assert again == data


def test_dump_empty():
    assert dump_ini({}) == ""


def test_dump_empty_section_round_trip():
    data = {"": {"k": "v"}, "s": {}}
    again = parse_ini(dump_ini(data))
    assert again[""]["k"] == "v"
    assert again["s"] == {}
