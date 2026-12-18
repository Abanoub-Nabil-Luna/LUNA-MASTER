"""اختبارات luna_bill_reminder — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bill_reminder import (
    bill_status,
    days_until,
    late_fee,
    monthly_total,
    upcoming,
)


def test_days_until():
    assert days_until(10, 5) == 5
    assert days_until(5, 5) == 0
    assert days_until(3, 28) == 5
    try:
        days_until(32, 5)
        assert False
    except ValueError:
        pass


def test_upcoming():
    bills = {"rent": 5, "internet": 10, "electricity": 12}
    result = upcoming(bills, 5, 7)
    assert result == [("rent", 0), ("internet", 5), ("electricity", 7)]
    assert upcoming(bills, 5, 0) == [("rent", 0)]
    try:
        upcoming("x", 5)
        assert False
    except ValueError:
        pass


def test_monthly_total():
    amounts = {"rent": 2000, "internet": 300.5}
    assert monthly_total(amounts) == 2300.5
    assert monthly_total({}) == 0.0


def test_late_fee():
    assert late_fee(1000, 2) == 20.0
    assert late_fee(1000, 0) == 0.0
    try:
        late_fee(-1, 2)
        assert False
    except ValueError:
        pass


def test_bill_status():
    assert bill_status(0) == "due_today"
    assert bill_status(2) == "soon"
    assert bill_status(10) == "ok"
    try:
        bill_status(-1)
        assert False
    except ValueError:
        pass
