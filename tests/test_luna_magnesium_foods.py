"""اختبارات luna_magnesium_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_magnesium_foods import (
    deficiency_risk,
    handful_snack,
    magnesium_mg,
    ranking,
    snack_combo,
)


def test_magnesium_mg():
    assert magnesium_mg("almonds", 100) == 270.0
    assert magnesium_mg("spinach", 200) == 158.0
    assert magnesium_mg("avocado", 0) == 0.0
    try:
        magnesium_mg("rice", 100)
        assert False
    except KeyError:
        pass


def test_handful_snack():
    out = handful_snack("almonds")
    assert out == 81.0
    assert handful_snack("avocado") == 8.7
    try:
        handful_snack("popcorn")
        assert False
    except KeyError:
        pass


def test_deficiency_risk():
    assert deficiency_risk(380) == "low"
    assert deficiency_risk(260) == "moderate"
    assert deficiency_risk(100) == "high"
    try:
        deficiency_risk(-1)
        assert False
    except ValueError:
        pass


def test_snack_combo():
    out = snack_combo(["almonds", "pumpkin_seeds"])
    assert out == round(270 * 0.3 + 262 * 0.3, 1)
    assert snack_combo([]) == 0.0


def test_ranking():
    ranked = ranking()
    assert ranked[0][0] == "almonds"
    assert ranked[-1][0] == "avocado"
    assert len(ranked) == 6
