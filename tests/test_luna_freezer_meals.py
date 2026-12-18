"""اختبارات luna_freezer_meals — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_freezer_meals import (
    defrost_hours,
    expiry_months,
    oldest_first,
    portion_tracking,
    shelf_life,
)


def test_shelf_life():
    assert shelf_life("soup") == 3
    assert shelf_life("berries") == 6
    try:
        shelf_life("ice_cream_cake")
        assert False
    except KeyError:
        pass


def test_expiry_months():
    assert expiry_months(1, "cooked_rice") == 2
    assert expiry_months(11, "soup") == 2
    assert expiry_months(6, "berries") == 12
    try:
        expiry_months(0, "soup")
        assert False
    except ValueError:
        pass


def test_defrost_hours():
    assert defrost_hours(1) == 5.0
    assert defrost_hours(2.5) == 12.5
    try:
        defrost_hours(0)
        assert False
    except ValueError:
        pass


def test_portion_tracking():
    inventory = {"soup": 4, "bread": 2}
    assert portion_tracking(inventory) == 6
    assert portion_tracking({}) == 0
    try:
        portion_tracking([("soup", 1)])
        assert False
    except TypeError:
        pass
    try:
        portion_tracking({"soup": -1})
        assert False
    except ValueError:
        pass


def test_oldest_first():
    inventory = {"soup": 2, "bread": 3}
    dates = {"soup": "2024-03-01", "bread": "2024-01-15"}
    assert oldest_first(inventory, dates) == ["bread", "soup"]
    try:
        oldest_first({"soup": 1}, {})
        assert False
    except ValueError:
        pass
