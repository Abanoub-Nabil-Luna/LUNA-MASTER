"""اختبارات luna_yoga_flow — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_yoga_flow import (
    POSES,
    balance_poses,
    flow_seconds,
    flow_sequence,
    rest_ratio,
    rounds_time,
)


def test_flow_sequence():
    assert flow_sequence(["mountain", "down_dog"]) == ["mountain", "down_dog"]
    try:
        flow_sequence([])
        assert False
    except ValueError:
        pass
    try:
        flow_sequence(["levitate"])
        assert False
    except KeyError:
        pass


def test_flow_seconds():
    assert flow_seconds(["mountain", "cobra"]) == 60
    assert flow_seconds(["child"]) == 90
    assert "tree" in POSES


def test_rounds_time():
    assert rounds_time(["mountain"], 3) == 90
    assert rounds_time(["mountain", "cobra"], 2) == 120
    try:
        rounds_time(["mountain"], 0)
        assert False
    except ValueError:
        pass


def test_balance_poses():
    names = ["tree", "mountain", "warrior"]
    assert balance_poses(names) == ["tree", "warrior"]
    assert balance_poses(["child"]) == []


def test_rest_ratio():
    ratio = rest_ratio(["mountain", "cobra", "child"])
    assert ratio == round(20 / 150, 2)
    assert rest_ratio(["mountain"]) == 0.0
