"""اختبارات luna_n_queens — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_n_queens import (
    count_n_queens,
    first_solution_or_none,
    is_valid_placement,
    solve_n_queens,
)


def test_count():
    assert count_n_queens(0) == 1
    assert count_n_queens(1) == 1
    assert count_n_queens(2) == 0
    assert count_n_queens(3) == 0
    assert count_n_queens(4) == 2
    assert count_n_queens(5) == 10
    assert count_n_queens(6) == 4


def test_solve_shape():
    solutions = solve_n_queens(4)
    assert len(solutions) == 2
    for solution in solutions:
        assert sorted(solution) == [0, 1, 2, 3]


def test_limit():
    assert len(solve_n_queens(5, limit=3)) == 3


def test_valid():
    assert is_valid_placement([1, 3, 0, 2]) is True
    assert is_valid_placement([0, 1, 2, 3]) is False
    assert is_valid_placement([]) is True


def test_first():
    assert first_solution_or_none(4) is not None
    assert first_solution_or_none(2) is None


def test_bad():
    try:
        count_n_queens(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass
