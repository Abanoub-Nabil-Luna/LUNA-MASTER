"""اختبارات luna_csv_to_json — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_csv_to_json import (
    csv_text_to_records,
    guess_delimiter,
    parse_line,
    records_to_csv_text,
    rows_to_records,
)


def test_parse_simple():
    assert parse_line("a,b,c") == ["a", "b", "c"]
    assert parse_line("a;b", ";") == ["a", "b"]


def test_parse_quotes():
    assert parse_line('"a,x",b') == ["a,x", "b"]
    assert parse_line('"he said ""hi""",b') == ['he said "hi"', "b"]


def test_rows_to_records():
    rows = [["name", "age"], ["أ", "30"], ["ب", ""]]
    records = rows_to_records(rows)
    assert records == [{"name": "أ", "age": "30"}, {"name": "ب", "age": ""}]


def test_csv_text():
    records = csv_text_to_records("name,age\nx,1\n")
    assert records == [{"name": "x", "age": "1"}]


def test_guess_delimiter():
    assert guess_delimiter("a,b,c") == ","
    assert guess_delimiter("a;b;c") == ";"
    assert guess_delimiter("abc") == ","


def test_round_trip():
    records = [{"a": "1", "b": "x,y"}, {"a": "2", "b": "z"}]
    text = records_to_csv_text(records)
    parsed = csv_text_to_records(text)
    assert parsed == records
