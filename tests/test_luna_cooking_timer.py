"""اختبارات luna_cooking_timer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cooking_timer import (
    cook_doneness,
    doneness_scale,
    multi_step_schedule,
    parallel_steps,
    preheat_note,
)


def test_doneness():
    assert cook_doneness(10, 12) == "underdone"
    assert cook_doneness(12, 12) == "done"
    assert cook_doneness(14, 12) == "done"
    assert cook_doneness(20, 12) == "overdone"
    try:
        cook_doneness(-1, 10)
        assert False
    except ValueError:
        pass


def test_schedule():
    schedule = multi_step_schedule([("chop", 5), ("cook", 10)])
    assert schedule == [("chop", 0, 5), ("cook", 5, 15)]
    try:
        multi_step_schedule([("bad", 0)])
        assert False
    except ValueError:
        pass


def test_parallel():
    assert parallel_steps([("a", 10), ("b", 25)]) == 25
    assert parallel_steps([]) == 0


def test_scale():
    assert doneness_scale(50) == "rare"
    assert doneness_scale(55) == "medium"
    assert doneness_scale(65) == "well"
    assert doneness_scale(80) == "overdone"


def test_preheat():
    assert preheat_note(200, 150) == 50
    assert preheat_note(200, 250) == 0
    try:
        preheat_note(0, 20)
        assert False
    except ValueError:
        pass
