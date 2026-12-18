"""اختبارات luna_commute_steps — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_commute_steps import (
    commute_legs,
    daily_commute_goal,
    park_and_walk,
    stairs_bonus,
    walk_steps,
)


def test_walk_steps():
    assert walk_steps(2) == 2700
    assert walk_steps(0) == 0
    assert walk_steps(0.5) == 675
    try:
        walk_steps(-1)
        assert False
    except ValueError:
        pass


def test_commute_legs():
    out = commute_legs([("walk", 10), ("metro_walk", 10)])
    assert out == 1250
    assert commute_legs([]) == 0
    try:
        commute_legs([("fly", 10)])
        assert False
    except KeyError:
        pass


def test_daily_commute_goal():
    assert daily_commute_goal(2000, 2000) == 100
    assert daily_commute_goal(1000, 1000) == 50
    assert daily_commute_goal(3000, 3000) == 100
    try:
        daily_commute_goal(-1, 0)
        assert False
    except ValueError:
        pass


def test_stairs_bonus():
    assert stairs_bonus(5) == 100
    assert stairs_bonus(0) == 0
    try:
        stairs_bonus(-1)
        assert False
    except ValueError:
        pass


def test_park_and_walk():
    assert park_and_walk(20, 10) == 900
    assert park_and_walk(20, 0) == 0
