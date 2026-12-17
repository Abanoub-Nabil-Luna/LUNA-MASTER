"""اختبارات luna_md_tables — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_md_tables import (
    column,
    find_tables,
    parse_table,
    render_table,
    sort_rows,
    to_records,
)

TABLE = """
| الاسم | العمر | المدينة |
|:------|------:|:-------:|
| أحمد | 30 | القاهرة |
| سارة | 25 | الإسكندرية |
"""


def test_parse_header_rows():
    table = parse_table(TABLE.strip().splitlines())
    assert table["header"] == ["الاسم", "العمر", "المدينة"]
    assert len(table["rows"]) == 2
    assert table["rows"][0] == ["أحمد", "30", "القاهرة"]


def test_parse_alignments():
    table = parse_table(TABLE.strip().splitlines())
    assert table["align"] == ["left", "right", "center"]


def test_parse_without_edges():
    lines = ["a | b", "--- | ---", "1 | 2"]
    table = parse_table(lines)
    assert table["header"] == ["a", "b"]
    assert table["rows"] == [["1", "2"]]


def test_short_row_padded():
    lines = ["a | b | c", "--- | --- | ---", "1 | 2"]
    table = parse_table(lines)
    assert table["rows"] == [["1", "2", ""]]


def test_empty_table():
    table = parse_table([])
    assert table == {"header": [], "rows": [], "align": []}


def test_find_tables_multiple():
    text = "نص تمهيدي\n" + TABLE + "\nنص بيني\n\n| x | y |\n|---|---|\n| 1 | 2 |\n"
    tables = find_tables(text)
    assert len(tables) == 2
    assert tables[0]["header"][0] == "الاسم"
    assert tables[1]["header"] == ["x", "y"]


def test_to_records():
    records = to_records(parse_table(TABLE.strip().splitlines()))
    assert records[0] == {"الاسم": "أحمد", "العمر": "30", "المدينة": "القاهرة"}
    assert records[1]["العمر"] == "25"


def test_render_round_trip():
    table = parse_table(TABLE.strip().splitlines())
    rendered = render_table(table)
    again = parse_table(rendered.strip().splitlines())
    assert again["header"] == table["header"]
    assert again["rows"] == table["rows"]
    assert again["align"] == table["align"]


def test_render_empty():
    assert render_table({"header": [], "rows": [], "align": []}) == ""


def test_column():
    table = parse_table(TABLE.strip().splitlines())
    assert column(table, "العمر") == ["30", "25"]
    assert column(table, "غير موجود") == []


def test_sort_rows():
    table = parse_table(TABLE.strip().splitlines())
    ages = column(sort_rows(table, "العمر"), "العمر")
    assert ages == ["25", "30"]
    ages_desc = column(sort_rows(table, "العمر", reverse=True), "العمر")
    assert ages_desc == ["30", "25"]


def test_sort_missing_column_returns_same():
    table = parse_table(TABLE.strip().splitlines())
    assert sort_rows(table, "لا يوجد") == table
