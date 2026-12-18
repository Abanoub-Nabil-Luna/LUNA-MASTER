"""اختبارات luna_batch_cooking — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_batch_cooking import (
    containers,
    fridge_days,
    freeze_split,
    prep_time,
    scale_recipe,
)


def test_scale_recipe():
    scaled = scale_recipe({"rice": 200, "oil": 20}, 8)
    assert scaled == {"rice": 400.0, "oil": 40.0}
    try:
        scale_recipe({"rice": 200}, 0)
        assert False
    except ValueError:
        pass


def test_containers():
    assert containers({"soup": 1000}, 500) == 2
    assert containers({"soup": 1100}, 500) == 3
    try:
        containers({"soup": 100}, 0)
        assert False
    except ValueError:
        pass


def test_fridge_days():
    assert fridge_days(6, 2) == 3.0
    assert fridge_days(0, 2) == 0.0
    try:
        fridge_days(5, 0)
        assert False
    except ValueError:
        pass


def test_freeze_split():
    assert freeze_split(10, 4) == {"fridge": 4, "freezer": 6}
    assert freeze_split(2, 4) == {"fridge": 2, "freezer": 0}
    assert freeze_split(0) == {"fridge": 0, "freezer": 0}


def test_prep_time():
    assert prep_time(30, 1) == 30.0
    out = prep_time(30, 3)
    assert out == round(30 * (1 + 2 * 0.9), 1)
    try:
        prep_time(30, 0)
        assert False
    except ValueError:
        pass
