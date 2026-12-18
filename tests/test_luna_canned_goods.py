"""اختبارات luna_canned_goods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_canned_goods import (
    expires_in,
    is_expired,
    pantry_report,
    restock_alert,
    shelf_life_months,
)


def test_shelf_life_months():
    assert shelf_life_months("tuna") == 36
    assert shelf_life_months("beans") == 24
    try:
        shelf_life_months("sushi")
        assert False
    except KeyError:
        pass


def test_expires_in():
    assert expires_in(6, "beans") == 18
    assert expires_in(0, "tuna") == 36
    try:
        expires_in(-1, "beans")
        assert False
    except ValueError:
        pass


def test_is_expired():
    assert is_expired(25, "beans") is True
    assert is_expired(24, "beans") is True
    assert is_expired(10, "beans") is False


def test_pantry_report():
    items = {"beans": 22, "tuna": 35, "tomato_paste": 18}
    report = pantry_report(items)
    assert report[0]["item"] == "tomato_paste"
    assert report[0]["status"] == "expired"
    assert report[-1]["item"] == "tuna"
    assert report[-1]["status"] == "ok"


def test_restock_alert():
    items = {"beans": 22, "tuna": 30, "tomato_paste": 16}
    assert restock_alert(items) == ["beans", "tomato_paste"]
    assert restock_alert(items, 0) == []
    try:
        restock_alert(items, -1)
        assert False
    except ValueError:
        pass
