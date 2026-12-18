"""اختبارات luna_run_split — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_run_split import (
    average_split,
    negative_split,
    projected_finish,
    slowest_split,
    splits_consistency,
)


def test_consistency():
    assert splits_consistency([300, 310, 290]) == 20.0
    assert splits_consistency([300, 300]) == 0.0
    try:
        splits_consistency([300])
        assert False
    except ValueError:
        pass


def test_negative_split():
    assert negative_split([310, 300, 290, 280]) is True
    assert negative_split([280, 290, 300, 310]) is False
    assert negative_split([300, 300, 300, 300]) is False
    try:
        negative_split([300])
        assert False
    except ValueError:
        pass


def test_slowest_split():
    assert slowest_split([300, 320, 290]) == (1, 320.0)
    assert slowest_split([]) is None


def test_average_split():
    assert average_split([300, 300, 300]) == 300.0
    assert average_split([290, 310]) == 300.0
    try:
        average_split([])
        assert False
    except ValueError:
        pass


def test_projected_finish():
    assert projected_finish([300, 300], 2) == 600.0
    assert projected_finish([300, 310], 3) == 915.0
    assert projected_finish([300], 0) == 0.0
