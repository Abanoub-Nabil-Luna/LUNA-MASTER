"""اختبارات luna_zigzag_traverse — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_zigzag_traverse import (
    anti_diagonal_sum,
    boustrophedon_text,
    column_zigzag,
    row_zigzag,
    snake_indices,
    validate,
    wave_columns,
    zigzag,
)


GRID = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]


def test_validate():
    assert validate(GRID) == (3, 3)


def test_validate_empty():
    try:
        validate([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_zigzag_3x3():
    assert zigzag(GRID) == [1, 2, 4, 7, 5, 3, 6, 8, 9]


def test_zigzag_2x2():
    assert zigzag([[1, 2], [3, 4]]) == [1, 2, 3, 4]


def test_zigzag_single():
    assert zigzag([[7]]) == [7]


def test_row_zigzag():
    assert row_zigzag(GRID) == [1, 2, 3, 6, 5, 4, 7, 8, 9]


def test_column_zigzag():
    out = column_zigzag(GRID)
    assert out[:3] == [1, 4, 7]
    assert out[3:6] == [8, 5, 2]


def test_boustrophedon_text():
    out = boustrophedon_text("أ ب\nج د")
    lines = out.splitlines()
    assert lines[0] == "أ ب"
    assert lines[1] == "د ج"


def test_snake_indices():
    out = snake_indices(2, 3)
    assert out[0] == (0, 0)
    assert out[3] == (1, 2)
    assert out[-1] == (1, 0)


def test_snake_bad_dims():
    try:
        snake_indices(-1, 2)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_wave_columns():
    assert wave_columns([[1, 2], [3, 4]]) == [1, 3, 4, 2]


def test_anti_diagonal_sum():
    assert anti_diagonal_sum(GRID) == 15
    assert anti_diagonal_sum(GRID, offset=1) == 15
    assert anti_diagonal_sum(GRID, offset=-2) == 7


def test_anti_diagonal_out():
    try:
        anti_diagonal_sum(GRID, offset=99)
        assert False, "expected ValueError"
    except ValueError:
        pass
