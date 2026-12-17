"""اختبارات luna_climbing_stairs — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_climbing_stairs import (
    climb_stairs,
    climb_stairs_min_cost,
    climb_ways_paths,
    tribonacci_steps,
)


def test_climb():
    assert climb_stairs(2) == 2
    assert climb_stairs(3) == 3
    assert climb_stairs(5) == 8
    assert climb_stairs(0) == 1
    assert climb_stairs(-1) == 0


def test_custom_steps():
    assert climb_stairs(3, allowed=(1, 2, 3)) == 4
    assert climb_stairs(4, allowed=(1, 3)) == 3
    assert climb_stairs(5, allowed=()) == 0


def test_min_cost():
    assert climb_stairs_min_cost([10, 15, 20]) == 15
    assert climb_stairs_min_cost([1, 100, 1, 1, 1, 100, 1, 1, 100, 1]) == 6
    assert climb_stairs_min_cost([]) == 0
    assert climb_stairs_min_cost([7]) == 7


def test_paths():
    paths = climb_ways_paths(3)
    assert [1, 1, 1] in paths
    assert [1, 2] in paths
    assert [2, 1] in paths
    assert len(paths) == 3
    assert climb_ways_paths(2, allowed=(3,)) == []


def test_tribonacci():
    assert tribonacci_steps(3) == 4
    assert tribonacci_steps(4) == 7
    assert tribonacci_steps(0) == 1
