"""اختبارات luna_grocery_list — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_grocery_list import (
    GroceryList,
    categorize,
    estimate_cost,
)


def test_add_and_merge():
    a = GroceryList()
    a.add("موز", 2)
    a.add("موز", 1)
    assert a.items == {"موز": 3.0}
    b = GroceryList()
    b.add("تفاح", 4)
    merged = a.merged_with(b)
    assert merged.total_items() == 2
    assert merged.items["موز"] == 3.0


def test_remove():
    lst = GroceryList()
    lst.add("خبز")
    lst.remove("خبز")
    assert lst.total_items() == 0
    try:
        lst.remove("خبز")
        assert False
    except KeyError:
        pass


def test_add_errors():
    lst = GroceryList()
    try:
        lst.add("x", 0)
        assert False
    except ValueError:
        pass


def test_sorted():
    lst = GroceryList()
    lst.add("banana")
    lst.add("apple")
    assert lst.sorted_items() == [("apple", 1.0), ("banana", 1.0)]


def test_estimate():
    total = estimate_cost([("rice", 2), ("milk", 1)], {"rice": 10.0, "milk": 5.5})
    assert total == 25.5
    try:
        estimate_cost([("unknown", 1)], {})
        assert False
    except KeyError:
        pass


def test_categorize():
    grouped = categorize(
        [("rice", 1), ("milk", 1), ("bread", 1)],
        {"rice": "dry", "milk": "dairy"},
    )
    assert grouped == {"dairy": ["milk"], "dry": ["rice"], "other": ["bread"]}
