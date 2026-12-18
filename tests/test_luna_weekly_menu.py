"""اختبارات luna_weekly_menu — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_weekly_menu import (
    DAYS,
    build_menu,
    menu_calories,
    most_repeated,
    repeat_count,
    shopping_needs,
)


def test_build_menu():
    menu = build_menu(["grill", "soup"])
    assert len(menu) == 7
    assert menu["sat"] == "grill"
    assert menu["sun"] == "soup"
    assert menu["mon"] == "grill"
    try:
        build_menu([])
        assert False
    except ValueError:
        pass


def test_menu_calories():
    menu = {"sat": "grill", "sun": "soup"}
    db = {"grill": 600, "soup": 250}
    assert menu_calories(menu, db) == 850.0
    try:
        menu_calories({"sat": "pizza"}, db)
        assert False
    except KeyError:
        pass


def test_repeat_count():
    menu = build_menu(["grill", "soup"])
    counts = repeat_count(menu)
    assert counts["grill"] == 4
    assert counts["soup"] == 3


def test_most_repeated():
    menu = build_menu(["grill", "soup"])
    assert most_repeated(menu) == "grill"
    assert most_repeated({}) is None


def test_shopping_needs():
    menu = {"sat": "grill", "sun": "soup"}
    db = {"grill": ["chicken", "salt"], "soup": ["lentils", "salt"]}
    needs = shopping_needs(menu, db)
    assert needs["salt"] == 2
    assert needs["chicken"] == 1
    assert needs["lentils"] == 1
    try:
        shopping_needs(menu, {"grill": ["x"]})
        assert False
    except KeyError:
        pass
