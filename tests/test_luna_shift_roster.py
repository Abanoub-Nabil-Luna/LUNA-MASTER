"""اختبارات luna_shift_roster — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_shift_roster import (
    coverage_gaps,
    max_consecutive,
    off_days,
    rotate_roster,
    workload_balance,
)


def test_rotate():
    assert rotate_roster(["a", "b"], 4) == ["a", "b", "a", "b"]
    assert rotate_roster([], 3) == []
    try:
        rotate_roster(["a"], 0)
        assert False
    except ValueError:
        pass


def test_off_days():
    roster = off_days(["a", "b", "c"], 3, ["b"])
    assert roster == ["a", None, "c"]
    assert coverage_gaps(roster) == [1]


def test_balance():
    counts = workload_balance(["a", "b", "a"], ["a", "b"])
    assert counts == {"a": 2, "b": 1}
    try:
        workload_balance(["z"], ["a"])
        assert False
    except KeyError:
        pass


def test_consecutive():
    assert max_consecutive(["a", "b", None, "c"]) == 2
    assert max_consecutive([]) == 0
    assert max_consecutive([None, None]) == 0
