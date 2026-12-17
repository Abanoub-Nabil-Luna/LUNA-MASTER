"""اختبارات luna_exercise_sets — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_exercise_sets import (
    average_reps,
    best_set,
    one_rep_max,
    total_volume,
    volume,
)


def test_volume():
    assert volume(100, 5) == 500.0
    assert volume(0, 10) == 0.0
    try:
        volume(-10, 5)
        assert False
    except ValueError:
        pass


def test_total_volume():
    sets = [(100, 5), (80, 8)]
    assert total_volume(sets) == 1140.0
    assert total_volume([]) == 0.0


def test_best_set():
    sets = [(100, 5), (80, 8)]
    assert best_set(sets) == (80, 8)
    assert best_set([]) is None


def test_one_rep_max():
    assert one_rep_max(100, 5) == 116.7
    assert one_rep_max(100, 1) == 103.3
    try:
        one_rep_max(0, 5)
        assert False
    except ValueError:
        pass


def test_average_reps():
    assert average_reps([(100, 5), (80, 8)]) == 6.5
    assert average_reps([]) == 0.0
