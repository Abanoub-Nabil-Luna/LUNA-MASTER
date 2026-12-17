"""اختبارات luna_epoch_convert — دفعة w6."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_epoch_convert import (
    epoch_breakdown,
    from_epoch_days,
    to_epoch_days,
    to_epoch_seconds,
)


def test_days():
    assert to_epoch_days(date(1970, 1, 1)) == 0
    assert to_epoch_days("1970-01-02") == 1
    assert to_epoch_days(date(1970, 2, 1)) == 31


def test_round_trip():
    for value in (0, 1, 365, 19000):
        assert to_epoch_days(from_epoch_days(value)) == value


def test_seconds():
    seconds = to_epoch_seconds(date(1970, 1, 2))
    assert seconds == 86400


def test_breakdown():
    parts = epoch_breakdown(90061)
    assert parts == {"days": 1, "hours": 1, "minutes": 1, "seconds": 1}
    try:
        epoch_breakdown(-1)
        assert False
    except ValueError:
        pass


def test_zero():
    assert to_epoch_days("1970-01-01") == 0
