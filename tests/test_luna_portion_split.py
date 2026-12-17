"""اختبارات luna_portion_split — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_portion_split import (
    even_parts,
    leftover_after,
    split_by_counts,
    split_by_ratios,
    split_total,
)


def test_split_total():
    assert split_total(900, 3) == 300.0
    assert split_total(100, 3) == 33.33
    try:
        split_total(100, 0)
        assert False
    except ValueError:
        pass


def test_even_parts():
    assert even_parts(10, 3) == [4, 3, 3]
    assert sum(even_parts(10, 3)) == 10
    assert even_parts(7, 7) == [1, 1, 1, 1, 1, 1, 1]
    try:
        even_parts(5, 0)
        assert False
    except ValueError:
        pass


def test_split_by_ratios():
    assert split_by_ratios(100, [1, 1, 2]) == [25.0, 25.0, 50.0]
    try:
        split_by_ratios(90, [])
        assert False
    except ValueError:
        pass
    try:
        split_by_ratios(90, [0, 0])
        assert False
    except ValueError:
        pass
    try:
        split_by_ratios(90, [-1, 2])
        assert False
    except ValueError:
        pass


def test_split_by_counts():
    out = split_by_counts(7, [1, 2])
    assert out == [2, 5] and sum(out) == 7
    out3 = split_by_counts(10, [1, 1, 1])
    assert sum(out3) == 10 and max(out3) - min(out3) <= 1
    try:
        split_by_counts(10, [0, 0])
        assert False
    except ValueError:
        pass


def test_leftover_after():
    assert leftover_after(100, 30) == (3, 10.0)
    assert leftover_after(10, 3) == (3, 1.0)
    try:
        leftover_after(10, 0)
        assert False
    except ValueError:
        pass
