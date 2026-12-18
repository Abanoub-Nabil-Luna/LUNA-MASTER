"""اختبارات luna_kitchen_inventory — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_kitchen_inventory import (
    add_item,
    consume,
    depleted_items,
    inventory_value,
    shopping_list,
)


def test_add_item():
    inventory = {}
    add_item(inventory, "rice", 2.0)
    assert inventory["rice"]["quantity"] == 2.0
    add_item(inventory, "rice", 1.5)
    assert inventory["rice"]["quantity"] == 3.5
    try:
        add_item(inventory, "", 1)
        assert False
    except ValueError:
        pass
    try:
        add_item(inventory, "salt", -1)
        assert False
    except ValueError:
        pass


def test_consume():
    inventory = {"rice": {"quantity": 3.0, "unit": "kg"}}
    assert consume(inventory, "rice", 1.0) == 2.0
    try:
        consume(inventory, "rice", 5.0)
        assert False
    except ValueError:
        pass
    try:
        consume(inventory, "pasta", 1.0)
        assert False
    except KeyError:
        pass


def test_depleted_items():
    inventory = {
        "rice": {"quantity": 0.0, "unit": "kg"},
        "pasta": {"quantity": 1.0, "unit": "kg"},
        "salt": {"quantity": 0.0, "unit": "kg"},
    }
    assert depleted_items(inventory) == ["rice", "salt"]
    assert depleted_items({}) == []


def test_shopping_list():
    inventory = {"rice": {"quantity": 1.0, "unit": "kg"}}
    minimums = {"rice": 2.0, "pasta": 1.0}
    needs = shopping_list(inventory, minimums)
    assert needs == {"rice": 1.0, "pasta": 1.0}


def test_inventory_value():
    inventory = {
        "rice": {"quantity": 2.0, "unit": "kg"},
        "pasta": {"quantity": 1.0, "unit": "kg"},
    }
    prices = {"rice": 10.0, "pasta": 5.5}
    assert inventory_value(inventory, prices) == 25.5
    try:
        inventory_value(inventory, {"rice": 10.0})
        assert False
    except KeyError:
        pass
