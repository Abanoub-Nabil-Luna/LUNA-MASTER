"""اختبارات luna_inventory_expiry — دفعة w6."""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_inventory_expiry import ExpiryTracker


def test_register_and_days():
    tracker = ExpiryTracker()
    tracker.register("milk", "2024-01-10")
    assert tracker.days_left("milk", date(2024, 1, 5)) == 5
    assert tracker.days_left("milk", "2024-01-10") == 0
    assert tracker.days_left("milk", "2024-01-15") == -5


def test_expired():
    tracker = ExpiryTracker()
    tracker.register("a", "2024-01-01")
    tracker.register("b", "2024-02-01")
    assert tracker.expired("2024-01-15") == ["a"]
    assert tracker.expired("2023-12-01") == []


def test_expiring_within():
    tracker = ExpiryTracker()
    tracker.register("x", "2024-01-08")
    tracker.register("y", "2024-01-20")
    assert tracker.expiring_within("2024-01-05", 5) == ["x"]
    assert tracker.expiring_within("2024-01-05", 20) == ["x", "y"]
    try:
        tracker.expiring_within("2024-01-05", -1)
        assert False
    except ValueError:
        pass


def test_soonest():
    tracker = ExpiryTracker()
    tracker.register("late", "2024-06-01")
    tracker.register("early", "2024-01-01")
    assert tracker.soonest_expiry() == ("early", date(2024, 1, 1))
    assert ExpiryTracker().soonest_expiry() is None


def test_unknown():
    tracker = ExpiryTracker()
    try:
        tracker.days_left("ghost", "2024-01-01")
        assert False
    except KeyError:
        pass
