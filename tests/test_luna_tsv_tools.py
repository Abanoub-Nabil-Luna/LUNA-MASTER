"""اختبارات luna_tsv_tools — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tsv_tools import (
    align_columns,
    column_extract,
    parse_tsv_line,
    rows_to_tsv,
    transpose_rows,
    tsv_to_rows,
)


def test_parse():
    assert parse_tsv_line("a\tb\tc") == ["a", "b", "c"]
    assert parse_tsv_line("single") == ["single"]


def test_rows():
    rows = tsv_to_rows("a\tb\n1\t2\n\n")
    assert rows == [["a", "b"], ["1", "2"]]
    assert rows_to_tsv(rows) == "a\tb\n1\t2"


def test_column():
    rows = [["a", "b"], ["c", "d"]]
    assert column_extract(rows, 0) == ["a", "c"]
    assert column_extract(rows, 5) == []


def test_align():
    rows = [["a", "bb"], ["ccc", "d"]]
    aligned = align_columns(rows)
    assert aligned[0] == "a     bb"
    assert aligned[1] == "ccc   d"


def test_transpose():
    rows = [[1, 2], [3, 4]]
    assert transpose_rows(rows) == [[1, 3], [2, 4]]
    assert transpose_rows([]) == []
