"""اختبارات luna_dairy_basics — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dairy_basics import (
    best_value,
    dairy_info,
    expiry_check,
    protein_per_100_cal,
    protein_ranking,
)


def test_dairy_info():
    info = dairy_info("yogurt")
    assert info["protein"] == 10.0
    assert info["fridge_days"] == 14
    try:
        dairy_info("cream")
        assert False
    except KeyError:
        pass


def test_protein_ranking():
    ranked = protein_ranking()
    assert ranked[0] == "cheese"
    assert len(ranked) == 4


def test_protein_per_100_cal():
    assert protein_per_100_cal("yogurt") == 16.9
    assert protein_per_100_cal("milk") == 5.5
    try:
        protein_per_100_cal("cream")
        assert False
    except KeyError:
        pass


def test_best_value():
    assert best_value() == "yogurt"


def test_expiry_check():
    assert expiry_check("milk", 5) is True
    assert expiry_check("milk", 8) is False
    assert expiry_check("cheese", 21) is True
    try:
        expiry_check("milk", -1)
        assert False
    except ValueError:
        pass
