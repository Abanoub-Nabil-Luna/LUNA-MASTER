"""اختبارات luna_food_journal — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_food_journal import (
    add_entry,
    biggest_meal,
    by_meal,
    over_budget,
    total_calories,
)


def test_add_entry():
    journal = []
    entry = add_entry(journal, "breakfast", 300, "oats")
    assert entry["meal"] == "breakfast"
    assert len(journal) == 1
    try:
        add_entry(journal, "", 100)
        assert False
    except ValueError:
        pass
    try:
        add_entry(journal, "lunch", -5)
        assert False
    except ValueError:
        pass


def test_total_calories():
    journal = [
        {"meal": "breakfast", "calories": 300, "note": ""},
        {"meal": "lunch", "calories": 450.5, "note": ""},
    ]
    assert total_calories(journal) == 750.5
    assert total_calories([]) == 0.0


def test_by_meal():
    journal = [
        {"meal": "breakfast", "calories": 300, "note": ""},
        {"meal": "breakfast", "calories": 100, "note": ""},
        {"meal": "lunch", "calories": 450, "note": ""},
    ]
    grouped = by_meal(journal)
    assert grouped["breakfast"] == 400.0
    assert grouped["lunch"] == 450.0


def test_biggest_meal():
    journal = [
        {"meal": "breakfast", "calories": 300, "note": ""},
        {"meal": "lunch", "calories": 450, "note": ""},
    ]
    assert biggest_meal(journal) == "lunch"
    assert biggest_meal([]) is None


def test_over_budget():
    journal = [{"meal": "lunch", "calories": 600, "note": ""}]
    assert over_budget(journal, 500) is True
    assert over_budget(journal, 700) is False
    try:
        over_budget(journal, -1)
        assert False
    except ValueError:
        pass
