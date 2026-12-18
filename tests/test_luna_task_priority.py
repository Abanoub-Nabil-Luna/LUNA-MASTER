"""اختبارات luna_task_priority — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_task_priority import (
    drop_list,
    priority_score,
    quadrant,
    rank_tasks,
    top_tasks,
)


def test_priority_score():
    assert priority_score(5, 5) == 15
    assert priority_score(1, 1) == 3
    try:
        priority_score(0, 5)
        assert False
    except ValueError:
        pass
    try:
        priority_score(3, 6)
        assert False
    except ValueError:
        pass


def test_quadrant():
    assert quadrant(4, 4) == "do_now"
    assert quadrant(4, 1) == "schedule"
    assert quadrant(1, 4) == "delegate"
    assert quadrant(1, 1) == "drop"
    try:
        quadrant(6, 1)
        assert False
    except ValueError:
        pass


def test_rank_tasks():
    tasks = {"a": (4, 4), "b": (1, 1), "c": (4, 4)}
    ranked = rank_tasks(tasks)
    assert ranked[0][1] == 12
    assert ranked[-1][0] == "b"


def test_top_tasks():
    tasks = {"a": (5, 5), "b": (3, 3), "c": (1, 1)}
    assert top_tasks(tasks, 1) == ["a"]
    try:
        top_tasks(tasks, 0)
        assert False
    except ValueError:
        pass


def test_drop_list():
    tasks = {"a": (1, 1), "b": (4, 4), "c": (2, 2)}
    assert drop_list(tasks) == ["a"]
    assert drop_list({}) == []
