"""اختبارات luna_meal_prep — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meal_prep import (
    batches_needed,
    containers_needed,
    portion_cost,
    prep_schedule,
    shopping_scale,
)


def test_batches_needed():
    assert batches_needed(4, 10) == 3
    assert batches_needed(4, 8) == 2
    assert batches_needed(4, 0) == 0
    try:
        batches_needed(0, 5)
        assert False
    except ValueError:
        pass


def test_containers_needed():
    assert containers_needed(17, 5) == 4
    assert containers_needed(15, 5) == 3
    assert containers_needed(0, 5) == 0
    try:
        containers_needed(5, 0)
        assert False
    except ValueError:
        pass


def test_prep_schedule():
    assert prep_schedule(5, 2) == [3, 2]
    assert prep_schedule(4, 3) == [2, 1, 1]
    assert prep_schedule(0, 2) == [0, 0]
    assert sum(prep_schedule(7, 3)) == 7
    try:
        prep_schedule(3, 0)
        assert False
    except ValueError:
        pass


def test_portion_cost():
    assert portion_cost(45.0, 3) == 15.0
    try:
        portion_cost(45.0, 0)
        assert False
    except ValueError:
        pass


def test_shopping_scale():
    assert shopping_scale(200, 3) == 600.0
    assert shopping_scale(200, 0) == 0.0
    try:
        shopping_scale(200, -1)
        assert False
    except ValueError:
        pass
