"""اختبارات luna_josephus_general — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_josephus_general import (
    circle_split,
    josephus_order,
    josephus_step_count,
    josephus_survivor,
    last_two_survivors,
)


def test_survivor_classic():
    assert josephus_survivor(5, 2) == 2
    assert josephus_survivor(7, 3) == 3
    assert josephus_survivor(1, 1) == 0


def test_survivor_errors():
    try:
        josephus_survivor(0, 2)
        assert False
    except ValueError:
        pass
    try:
        josephus_survivor(5, 0)
        assert False
    except ValueError:
        pass


def test_order_consistent():
    order = josephus_order(5, 2)
    assert sorted(order) == [1, 2, 3, 4, 5]
    assert order[-1] == josephus_survivor(5, 2) + 1


def test_last_two():
    pair = last_two_survivors(5, 2)
    assert len(pair) == 2
    assert sorted(pair) == sorted(josephus_order(5, 2)[-2:])


def test_step_count():
    order = josephus_order(5, 2)
    target = order[0]
    assert josephus_step_count(5, 2, target) == 1


def test_circle_split():
    pairs = circle_split(3, 1)
    assert pairs[0][0] == 1
    assert pairs[1][0] == 2
    assert pairs[2][0] == 3
