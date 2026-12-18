"""اختبارات luna_sugar_limit — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sugar_limit import (
    hidden_sugar_items,
    limit_for,
    over_limit,
    sugar_report,
    teaspoons,
)


def test_limit_for():
    assert limit_for("female") == 25.0
    assert limit_for("male") == 36.0
    try:
        limit_for("other")
        assert False
    except ValueError:
        pass


def test_teaspoons():
    assert teaspoons(20) == 5.0
    assert teaspoons(0) == 0.0
    try:
        teaspoons(-1)
        assert False
    except ValueError:
        pass


def test_over_limit():
    assert over_limit(30, "female") is True
    assert over_limit(20, "female") is False
    assert over_limit(40, "male") is True


def test_sugar_report():
    report = sugar_report(20, "female")
    assert report["grams"] == 20.0
    assert report["teaspoons"] == 5.0
    assert report["pct"] == 80.0
    assert report["status"] == "ok"
    report = sugar_report(40, "female")
    assert report["status"] == "over"


def test_hidden_sugar_items():
    items = {"soda": 39, "yogurt": 8, "candy": 15}
    assert hidden_sugar_items(items) == ["candy", "soda"]
    assert hidden_sugar_items({}) == []
