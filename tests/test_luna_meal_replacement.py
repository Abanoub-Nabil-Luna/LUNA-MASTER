"""اختبارات luna_meal_replacement — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meal_replacement import (
    compare_products,
    passes_checks,
    replacement_score,
    verdict,
    weekly_usage,
)


def test_passes_checks():
    checks = passes_checks(20, 5, 10, 400)
    assert all(checks.values())
    checks = passes_checks(10, 5, 10, 400)
    assert checks["protein_ok"] is False
    try:
        passes_checks(-1, 5, 10, 400)
        assert False
    except ValueError:
        pass


def test_replacement_score():
    assert replacement_score(20, 5, 10, 400) == 100.0
    assert replacement_score(10, 2, 20, 700) == 0.0


def test_verdict():
    assert verdict(100) == "recommended"
    assert verdict(60) == "acceptable"
    assert verdict(25) == "avoid"
    try:
        verdict(150)
        assert False
    except ValueError:
        pass


def test_weekly_usage():
    assert weekly_usage(2) == "reasonable"
    assert weekly_usage(4) == "pushing_it"
    assert weekly_usage(6) == "too_many"
    try:
        weekly_usage(8)
        assert False
    except ValueError:
        pass


def test_compare_products():
    products = {
        "shake_a": (20, 5, 10, 400),
        "shake_b": (10, 2, 20, 700),
    }
    ranked = compare_products(products)
    assert ranked[0][0] == "shake_a"
    assert ranked[0][1] == 100.0
    try:
        compare_products({"only_one": (20, 5, 10, 400)})
        assert False
    except ValueError:
        pass
