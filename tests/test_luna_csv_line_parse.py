"""اختبارات luna_csv_line_parse — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_csv_line_parse import (
    build_line,
    count_columns,
    parse_csv,
    parse_line,
    rows_to_dicts,
)


def test_parse_line():
    assert parse_line("a,b,c") == ["a", "b", "c"]
    assert parse_line('"a,b",c') == ["a,b", "c"]
    assert parse_line('"say ""hi""",x') == ['say "hi"', "x"]
    assert parse_line("") == [""]
    assert parse_line("a;b", delimiter=";") == ["a", "b"]


def test_build_line():
    assert build_line(["a", "b"]) == "a,b"
    assert build_line(["a,b", "c"]) == '"a,b",c'
    assert build_line(['say "hi"']) == '"say ""hi"""'


def test_round_trip():
    fields = ["name", "age, years", 'quo"te']
    assert parse_line(build_line(fields)) == fields


def test_parse_csv():
    text = "name,age\nAli,30\nSara,25\n"
    rows = parse_csv(text, skip_header=True)
    assert rows == [["Ali", "30"], ["Sara", "25"]]
    assert parse_csv("") == []


def test_dicts():
    text = "name,age\nAli,30\n"
    rows = rows_to_dicts(text)
    assert rows == [{"name": "Ali", "age": "30"}]
    assert rows_to_dicts("only-header") == []


def test_columns():
    assert count_columns("a,b,c\n1,2") == 3
    assert count_columns("") == 0
