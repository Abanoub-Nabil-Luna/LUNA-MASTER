"""اختبارات luna_juice_vs_whole — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_juice_vs_whole import (
    fiber_loss,
    fiber_report,
    juice_fiber,
    recommendation,
    sugar_speed_comparison,
)


def test_fiber_loss():
    assert fiber_loss("apple", 100) == 3.52
    assert fiber_loss("orange", 100) == 2.48
    assert fiber_loss("apple", 0) == 0.0
    try:
        fiber_loss("melon", 100)
        assert False
    except KeyError:
        pass


def test_juice_fiber():
    assert juice_fiber("apple", 100) == 0.88
    assert juice_fiber("apple", 0) == 0.0
    try:
        juice_fiber("melon", 100)
        assert False
    except KeyError:
        pass


def test_recommendation():
    assert recommendation("apple", 100) == "whole_better"
    assert recommendation("apple", 100, "convenience") == "juice_ok"
    try:
        recommendation("apple", 100, "taste")
        assert False
    except ValueError:
        pass


def test_sugar_speed_comparison():
    assert sugar_speed_comparison() == {"whole": "slow", "juice": "fast"}


def test_fiber_report():
    report = fiber_report({"apple": 100})
    assert report["apple"]["whole"] == 4.4
    assert report["apple"]["juice"] == 0.88
    try:
        fiber_report({})
        assert False
    except ValueError:
        pass
