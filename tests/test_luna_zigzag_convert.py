"""اختبارات luna_zigzag_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_zigzag_convert import (
    zigzag_convert,
    zigzag_grid,
    zigzag_rows_count,
)


def test_convert():
    assert zigzag_convert("PAYPALISHIRING", 3) == "PAHNAPLSIIGYIR"
    assert zigzag_convert("PAYPALISHIRING", 4) == "PINALSIGYAHRPI"
    assert zigzag_convert("AB", 1) == "AB"
    assert zigzag_convert("A", 5) == "A"


def test_grid():
    grid = zigzag_grid("ABCDEF", 3)
    assert grid[0] == ["A", "E"]
    assert grid[1] == ["B", "D", "F"]
    assert grid[2] == ["C"]


def test_rows_count():
    assert zigzag_rows_count("ABC", 5) == 3
    assert zigzag_rows_count("", 3) == 0


def test_bad():
    try:
        zigzag_convert("abc", 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_length_preserved():
    text = "HELLOZIGZAG"
    assert len(zigzag_convert(text, 3)) == len(text)
