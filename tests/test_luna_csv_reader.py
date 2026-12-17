"""اختبارات luna_csv_reader — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_csv_reader import (
    column,
    parse_field,
    parse_records,
    parse_rows,
    rows_to_text,
    sniff_delim,
)


def test_simple_rows():
    rows = parse_rows("a,b,c\n1,2,3\n")
    assert rows == [["a", "b", "c"], ["1", "2", "3"]]


def test_quoted_field_with_delimiter():
    rows = parse_rows('name,note\n"Ali, Sr",ok\n')
    assert rows[1] == ["Ali, Sr", "ok"]


def test_escaped_quotes_inside_quoted_field():
    rows = parse_rows('q\n"he said ""hi"""\n')
    assert rows[1] == ['he said "hi"']


def test_multiline_quoted_field():
    text = 'a,b\n"line1\nline2",z\n'
    rows = parse_rows(text)
    assert rows[1] == ["line1\nline2", "z"]


def test_crlf_rows():
    rows = parse_rows("a,b\r\n1,2\r\n")
    assert rows == [["a", "b"], ["1", "2"]]


def test_trailing_newline_no_ghost_row():
    rows = parse_rows("a,b\n1,2\n")
    assert len(rows) == 2


def test_empty_lines_skipped():
    rows = parse_rows("\n\na,b\n\n1,2\n\n")
    assert rows == [["a", "b"], ["1", "2"]]


def test_custom_delimiter():
    rows = parse_rows("a;b\n1;2\n", delim=";")
    assert rows == [["a", "b"], ["1", "2"]]


def test_sniff_delim_variants():
    assert sniff_delim("a,b,c\n1,2,3\n") == ","
    assert sniff_delim("a;b;c\n1;2;3\n") == ";"
    assert sniff_delim("a\tb\n1\t2\n") == "\t"
    assert sniff_delim("a|b\n1|2\n") == "|"
    assert sniff_delim("no delim here\n") == ","
    assert sniff_delim("") == ","


def test_parse_records_headers_and_padding():
    text = "id,name\n1,Ahmed\n2,Sara\n"
    records = parse_records(text)
    assert records[0] == {"id": "1", "name": "Ahmed"}
    assert records[1]["name"] == "Sara"


def test_parse_records_short_row_padded():
    text = "a,b,c\n1,2\n"
    records = parse_records(text)
    assert records[0] == {"a": "1", "b": "2", "c": ""}


def test_parse_records_empty():
    assert parse_records("") == []
    assert parse_records("\n\n") == []


def test_parse_records_sniffs_automatically():
    records = parse_records("x;y\n1;2\n")
    assert records == [{"x": "1", "y": "2"}]


def test_column_extraction():
    records = [{"a": "1", "b": "x"}, {"a": "2", "b": "y"}]
    assert column(records, "a") == ["1", "2"]
    assert column(records, "zzz") == ["", ""]


def test_rows_to_text_round_trip():
    rows = [["a", "b"], ["1", "2,5"], ['say "x"', "y"]]
    text = rows_to_text(rows)
    assert parse_rows(text) == rows


def test_rows_to_text_multiline_round_trip():
    rows = [["m"], ["line1\nline2"]]
    assert parse_rows(rows_to_text(rows)) == rows


def test_rows_to_text_empty():
    assert rows_to_text([]) == ""


def test_parse_field_states():
    value, pos, state = parse_field("ab,cd", 0, ",")
    assert (value, state) == ("ab", "field")
    assert pos == 3
    value, pos, state = parse_field("cd", 0, ",")
    assert (value, state) == ("cd", "eof")
