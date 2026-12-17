"""اختبارات luna_sprint_burndown — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sprint_burndown import (
    burndown_variance,
    ideal_burndown,
    projected_finish,
    velocity_from_sprints,
)


def test_ideal():
    line = ideal_burndown(10, 5)
    assert line[0] == 10
    assert line[-1] == 0
    assert len(line) == 6


def test_ideal_errors():
    try:
        ideal_burndown(10, 0)
        assert False
    except ValueError:
        pass
    try:
        ideal_burndown(-1, 5)
        assert False
    except ValueError:
        pass


def test_variance():
    variance = burndown_variance([10, 5, 0], [10, 6, 1])
    assert variance == [0, 1, 1]
    try:
        burndown_variance([1], [1, 2])
        assert False
    except ValueError:
        pass


def test_projected():
    assert projected_finish(10, [3, 3, 4]) == 3
    assert projected_finish(10, [3, 3]) is None


def test_velocity():
    assert velocity_from_sprints([30, 40, 50]) == 40.0
    assert velocity_from_sprints([]) == 0.0
    try:
        velocity_from_sprints([-5])
        assert False
    except ValueError:
        pass
