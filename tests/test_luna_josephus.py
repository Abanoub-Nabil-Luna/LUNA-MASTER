"""اختبارات luna_josephus — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_josephus import (
    circular_remain,
    hot_potato,
    josephus_order,
    josephus_survivor,
)


def test_survivor():
    assert josephus_survivor(5, 2) == 2
    assert josephus_survivor(7, 3) == 3
    assert josephus_survivor(1, 1) == 0
    assert josephus_survivor(6, 5) == 4


def test_order():
    assert josephus_order(5, 2) == [1, 3, 0, 4, 2]
    assert josephus_order(1, 3) == [0]
    assert len(josephus_order(10, 7)) == 10


def test_bad():
    try:
        josephus_survivor(0, 2)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        josephus_order(5, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_remain():
    assert circular_remain(5, 2, 3) == [0, 2, 4]
    assert circular_remain(5, 2, 5) == [0, 1, 2, 3, 4]
    assert circular_remain(3, 1, 1) == [2]


def test_hot_potato():
    assert hot_potato(["a", "b", "c", "d"], 2) == "b"
    assert hot_potato(["solo"], 5) == "solo"
