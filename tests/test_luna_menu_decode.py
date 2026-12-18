"""اختبارات luna_menu_decode — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_menu_decode import (
    cooking_method,
    decode_dish,
    healthiness,
    suspicious_healthy,
)


def test_decode_dish():
    decoded = decode_dish("Crispy fried chicken with creamy sauce")
    assert decoded["red_flags"] == ["crispy", "fried", "creamy"]
    assert decoded["green_flags"] == []
    clean = decode_dish("Grilled fresh fish")
    assert clean["green_flags"] == ["grilled", "fresh"]
    try:
        decode_dish("")
        assert False
    except ValueError:
        pass


def test_healthiness():
    assert healthiness("Grilled steamed vegetables") == 7
    assert healthiness("Fried crispy chicken") == 3
    assert healthiness("Plain rice") == 5
    assert healthiness("Fresh grilled roasted baked") == 9


def test_cooking_method():
    assert cooking_method("Steamed broccoli with fried tofu") == "steamed"
    assert cooking_method("House special soup") is None
    assert cooking_method("Crispy fries") == "crispy"


def test_suspicious_healthy():
    assert suspicious_healthy("Healthy salad with crispy chicken") is True
    assert suspicious_healthy("Crispy fried wings") is False
    assert suspicious_healthy("Fresh salad") is False
