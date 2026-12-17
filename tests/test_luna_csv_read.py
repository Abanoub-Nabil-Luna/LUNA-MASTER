"""اختبارات luna_csv_read — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_csv_read import (
    column,
    count_records,
    detect_delimiter,
    parse_line,
    parse_text,
    rows_as_dicts,
    summary_column,
    to_rows_of_ints,
)


BASIC = "name,age,city\nأحمد,30,القاهرة\nسارة,25,أسوان\n"


def test_parse_line_simple():
    assert parse_line("a,b,c") == ["a", "b", "c"]


def test_parse_line_quoted():
    assert parse_line('"a,b",c') == ["a,b", "c"]


def test_parse_line_escaped_quotes():
    assert parse_line('"say ""hi""",x') == ['say "hi"', "x"]


def test_parse_line_semicolon():
    assert parse_line("a;b", delimiter=";") == ["a", "b"]


def test_parse_text_with_header():
    header, rows = parse_text(BASIC)
    assert header == ["name", "age", "city"]
    assert len(rows) == 2
    assert rows[0] == ["أحمد", "30", "القاهرة"]


def test_parse_text_no_header():
    header, rows = parse_text("1,2\n3,4", has_header=False)
    assert header is None
    assert rows == [["1", "2"], ["3", "4"]]


def test_parse_text_empty():
    assert parse_text("") == (None, [])


def test_rows_as_dicts():
    records = rows_as_dicts(BASIC)
    assert records[0]["name"] == "أحمد"
    assert records[1]["age"] == "25"


def test_column_by_name():
    assert column(BASIC, "city") == ["القاهرة", "أسوان"]


def test_column_by_index():
    assert column(BASIC, 1) == ["30", "25"]


def test_column_missing():
    try:
        column(BASIC, "ghost")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_column_missing_skip():
    assert column("a,b\n1", "b", skip_missing=True) == [""]


def test_detect_delimiter():
    assert detect_delimiter("a,b,c") == ","
    assert detect_delimiter("a;b;c") == ";"
    assert detect_delimiter("a\tb") == "\t"
    assert detect_delimiter("a،b") == "،"


def test_detect_delimiter_none():
    try:
        detect_delimiter("abc")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_to_rows_of_ints():
    out = to_rows_of_ints("1,2\nx,4")
    assert out == [[1, 2], ["x", 4]]


def test_count_records():
    assert count_records(BASIC) == 2


def test_summary_column():
    out = summary_column(BASIC, "age")
    assert out["min"] == 25.0
    assert out["max"] == 30.0
    assert out["sum"] == 55.0
