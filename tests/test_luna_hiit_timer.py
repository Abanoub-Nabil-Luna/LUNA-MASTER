"""اختبارات luna_hiit_timer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hiit_timer import (
    circuits,
    intensity_label,
    round_seconds,
    session_seconds,
    work_ratio,
)


def test_round_seconds():
    assert round_seconds() == 60


def test_session_seconds():
    assert session_seconds(10) == 580
    assert session_seconds(1) == 40
    try:
        session_seconds(0)
        assert False
    except ValueError:
        pass


def test_work_ratio():
    assert work_ratio() == 66.7


def test_circuits():
    result = circuits(4, 10)
    assert result == {"circuits": 2, "leftover": 2}
    result = circuits(5, 10)
    assert result == {"circuits": 2, "leftover": 0}
    try:
        circuits(0, 10)
        assert False
    except ValueError:
        pass


def test_intensity_label():
    assert intensity_label(3) == "light"
    assert intensity_label(10) == "moderate"
    assert intensity_label(30) == "intense"
    try:
        intensity_label(0)
        assert False
    except ValueError:
        pass
