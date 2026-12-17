"""اختبارات luna_story_points — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_story_points import (
    FIBONACCI_SCALE,
    biggest_item,
    nearest_point,
    points_histogram,
    split_backlog,
    total_points,
)


def test_nearest():
    assert nearest_point(4) == 3
    assert nearest_point(6) == 5
    assert nearest_point(2.5) == 2
    assert nearest_point(0) == 1
    try:
        nearest_point(-1)
        assert False
    except ValueError:
        pass


def test_total():
    items = [("a", 3), ("b", 5)]
    assert total_points(items) == 8
    assert total_points([]) == 0
    try:
        total_points([("a", -1)])
        assert False
    except ValueError:
        pass


def test_biggest():
    items = [("a", 3), ("b", 8)]
    assert biggest_item(items) == ("b", 8)
    assert biggest_item([]) is None


def test_split():
    items = [("a", 5), ("b", 3), ("c", 8)]
    sprints = split_backlog(items, 8)
    assert len(sprints) == 2
    assert sum(int(pair[1]) for pair in sprints[0]) <= 8
    try:
        split_backlog([("x", 9)], 8)
        assert False
    except ValueError:
        pass


def test_histogram():
    items = [("a", 3), ("b", 3), ("c", 5)]
    assert points_histogram(items) == {3: 2, 5: 1}
    assert len(FIBONACCI_SCALE) == 7

