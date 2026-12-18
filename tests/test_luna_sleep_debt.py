"""اختبارات luna_sleep_debt — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sleep_debt import (
    debt_verdict,
    nightly_debt,
    oversleep_hours,
    recovery_nights,
    weekly_debt,
)


def test_nightly_debt():
    assert nightly_debt(6) == -2.0
    assert nightly_debt(9) == 1.0
    assert nightly_debt(8) == 0.0
    try:
        nightly_debt(-1)
        assert False
    except ValueError:
        pass


def test_weekly_debt():
    nights = [7, 6, 8, 5, 7, 8, 9]
    expected = sum(nightly_debt(h) for h in nights)
    assert weekly_debt(nights) == expected
    assert weekly_debt([8] * 7) == 0.0


def test_debt_verdict():
    assert debt_verdict(-0.5) == "healthy"
    assert debt_verdict(-3) == "mild_debt"
    assert debt_verdict(-6) == "moderate_debt"
    assert debt_verdict(-12) == "severe_debt"
    assert debt_verdict(2) == "healthy"


def test_recovery_nights():
    assert recovery_nights(-5, 1.0) == 5
    assert recovery_nights(2) == 0
    assert recovery_nights(-0.4) == 0
    try:
        recovery_nights(-5, 0)
        assert False
    except ValueError:
        pass


def test_oversleep_hours():
    assert oversleep_hours([9, 10, 8]) == 3.0
    assert oversleep_hours([7, 6]) == 0.0
    assert oversleep_hours([]) == 0.0
