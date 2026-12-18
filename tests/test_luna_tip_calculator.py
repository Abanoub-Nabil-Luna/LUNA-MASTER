"""اختبارات luna_tip_calculator — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tip_calculator import (
    bill_summary,
    service_rating,
    split_bill,
    tip_amount,
    total_with_tip,
)


def test_tip_amount():
    assert tip_amount(100, 10) == 10.0
    assert tip_amount(100, 0) == 0.0
    try:
        tip_amount(-1, 10)
        assert False
    except ValueError:
        pass


def test_total_with_tip():
    assert total_with_tip(100, 15) == 115.0
    assert total_with_tip(50.5, 10) == 55.55


def test_split_bill():
    assert split_bill(120, 4) == 30.0
    assert split_bill(100, 3) == 33.33
    try:
        split_bill(100, 0)
        assert False
    except ValueError:
        pass


def test_service_rating():
    assert service_rating(25) == "excellent"
    assert service_rating(15) == "good"
    assert service_rating(12) == "fair"
    assert service_rating(5) == "poor"
    try:
        service_rating(-1)
        assert False
    except ValueError:
        pass


def test_bill_summary():
    summary = bill_summary(100, 10, 4)
    assert summary == {"tip": 10.0, "total": 110.0, "each": 27.5}
