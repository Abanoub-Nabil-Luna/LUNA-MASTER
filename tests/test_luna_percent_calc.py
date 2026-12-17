"""اختبارات luna_percent_calc — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_percent_calc import (
    change,
    compound,
    decrease,
    distribute,
    increase,
    is_within_tolerance,
    markup_and_margin,
    pct_of,
    percentage_point_difference,
    relative_difference,
    value_of_pct,
    weighted_average,
)


def test_pct_of():
    assert pct_of(25, 200) == 12.5
    assert pct_of(1, 3) > 33.0
    try:
        pct_of(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_value_of_pct():
    assert value_of_pct(50, 200) == 100.0
    assert value_of_pct(12.5, 200) == 25.0


def test_change():
    assert change(150, 100) == 50.0
    assert change(50, 100) == -50.0
    try:
        change(10, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_increase_decrease():
    assert increase(100, 10) == 110.0
    assert decrease(100, 25) == 75.0
    assert increase(decrease(200, 10), 10) < 200


def test_relative_difference_symmetric():
    assert relative_difference(100, 120) == relative_difference(120, 100)
    assert relative_difference(0, 0) == 0.0


def test_percentage_points():
    assert percentage_point_difference(45.5, 40.0) == 5.5


def test_distribute_exact():
    assert distribute(100, [1, 1, 1]) == [33, 33, 34]
    assert distribute(10, [1, 3]) == [3, 7]
    assert distribute(0, [1, 1]) == [0, 0]


def test_distribute_invalid():
    try:
        distribute(100, [])
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        distribute(100, [1, -2])
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        distribute(100, [0, 0])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_weighted_average():
    assert weighted_average([80, 90], [2, 1]) == (80 * 2 + 90 * 1) / 3
    try:
        weighted_average([1, 2], [0, 0])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_markup_margin():
    markup, margin = markup_and_margin(80, 100)
    assert markup == 25.0
    assert margin == 20.0


def test_compound():
    assert compound(1000, 10, 2) == 1000 * 1.1 ** 2
    assert compound(1000, 0, 5) == 1000
    try:
        compound(100, 5, -1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_tolerance():
    assert is_within_tolerance(105, 100, 5) is True
    assert is_within_tolerance(106, 100, 5) is False
    assert is_within_tolerance(0, 0, 5) is True
