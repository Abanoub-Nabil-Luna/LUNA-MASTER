"""اختبارات luna_number_format — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_number_format import (
    clamp,
    format_bytes,
    format_number,
    format_percent,
    from_arabic_indicators,
    group_thousands,
    ordinal_suffix,
    parse_int,
    parse_number,
    to_arabic_indicators,
)


def test_group_thousands():
    assert group_thousands("1234567") == "1,234,567"
    assert group_thousands("123") == "123"
    assert group_thousands("-9876543") == "-9,876,543"
    assert group_thousands("1234", sep=".", size=2) == "12.34"


def test_group_invalid_size():
    try:
        group_thousands("1", size=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_format_number():
    assert format_number(1234567.891, 2) == "1,234,567.89"
    assert format_number(-1234.5, 1) == "-1,234.5"
    assert format_number(0) == "0"
    assert format_number(9999, sep=".") == "9.999"


def test_format_percent():
    assert format_percent(0.125) == "12.5%"
    assert format_percent(0.5, 0) == "50%"
    assert format_percent(1.0) == "100.0%"


def test_format_bytes():
    assert format_bytes(500) == "500 B"
    assert format_bytes(2048) == "2.0 KB"
    assert format_bytes(1536, 2) == "1.50 KB"
    assert format_bytes(1024 ** 3) == "1.0 GB"
    assert format_bytes(1024 ** 5) == "1.0 TB"


def test_arabic_indicators_round_trip():
    arabic = to_arabic_indicators("123.45")
    assert arabic == "١٢٣.٤٥"
    assert from_arabic_indicators(arabic) == "123.45"


def test_parse_number_tolerant():
    assert parse_number("1,234.5") == 1234.5
    assert parse_number("١٢٣") == 123
    assert parse_number("12.5%") == 12.5
    assert parse_number("  ٤٢  ") == 42


def test_parse_number_empty_raises():
    try:
        parse_number("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_parse_int():
    assert parse_int("1,000") == 1000
    assert parse_int("bad", default=-1) == -1
    try:
        parse_int("bad")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ordinal_suffix():
    assert ordinal_suffix(1) == "1st"
    assert ordinal_suffix(2) == "2nd"
    assert ordinal_suffix(3) == "3rd"
    assert ordinal_suffix(4) == "4th"
    assert ordinal_suffix(11) == "11th"
    assert ordinal_suffix(112) == "112th"
    assert ordinal_suffix(121) == "121st"


def test_clamp():
    assert clamp(5, 0, 10) == 5
    assert clamp(-5, 0, 10) == 0
    assert clamp(15, 0, 10) == 10


def test_clamp_invalid_range():
    try:
        clamp(1, 10, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
