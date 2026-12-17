"""اختبارات luna_csv_writer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_csv_writer import (
    build_row,
    build_table,
    escape_field,
    field_count,
    from_dicts,
    quoted_count,
    standard_write,
    stats,
    to_semicolon,
    to_tsv,
    validate_row,
)


def test_escape_plain():
    assert escape_field("hello") == "hello"
    assert escape_field(None) == ""


def test_escape_needs_quotes():
    assert escape_field("a,b") == '"a,b"'
    assert escape_field('say "hi"') == '"say ""hi"""'
    assert escape_field("line\nbreak") == '"line\nbreak"'


def test_build_row():
    assert build_row(["a", 1, "b c"]) == "a,1,b c"
    assert build_row(["a,b", "c"]) == '"a,b",c'


def test_build_row_semicolon():
    assert build_row(["a;b", "c"], delimiter=";") == '"a;b";c'
    assert build_row(["a,b", "c"], delimiter=";") == "a,b;c"


def test_build_table():
    out = build_table([[1, "أحمد"], [2, "ليلى"]], headers=["id", "اسم"])
    lines = out.strip().split("\n")
    assert lines[0] == "id,اسم"
    assert lines[1] == "1,أحمد"
    assert out.endswith("\n")


def test_build_table_no_headers():
    out = build_table([[1, 2]], include_headers=False)
    assert out == "1,2\n"


def test_from_dicts_inferred_columns():
    out = from_dicts([{"a": 1, "b": 2}, {"a": 3, "c": 4}])
    lines = out.strip().split("\n")
    assert lines[0] == "a,b,c"
    assert lines[1] == "1,2,"
    assert lines[2] == "3,,4"


def test_from_dicts_explicit_columns():
    out = from_dicts([{"a": 1, "b": 2}], columns=["b", "a"])
    assert out == "b,a\n2,1\n"


def test_from_dicts_empty():
    assert from_dicts([]) == ""


def test_standard_write_compatible():
    out = standard_write([["a,b", "c"]], headers=["x", "y"])
    assert '"a,b"' in out


def test_quoted_count():
    assert quoted_count('"a,b",plain') == 1
    assert quoted_count("plain,plain") == 0


def test_field_count():
    assert field_count('"a,b",c') == 2
    assert field_count("a,b,c") == 3


def test_validate_row():
    assert validate_row([1, 2, 3], 3) is True
    try:
        validate_row([1, 2], 3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_to_tsv():
    assert to_tsv([["أ", "ب"]]) == "أ\tب\n"


def test_to_semicolon():
    assert to_semicolon([[1, 2]]) == "1;2\n"


def test_stats():
    s = stats('a,"b,c"\n1,2\n')
    assert s["rows"] == 2
    assert s["columns"] == 2
    assert s["quoted_fields"] == 1
    assert stats("")["rows"] == 0
