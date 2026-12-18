"""اختبارات luna_protein_intake — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_protein_intake import (
    daily_intake,
    deficit,
    meets_target,
    protein_grams,
    top_sources,
)


def test_protein_grams():
    assert protein_grams("chicken", 100) == 31.0
    assert protein_grams("chicken", 200) == 62.0
    assert protein_grams("eggs", 0) == 0.0
    try:
        protein_grams("fish_stick", 100)
        assert False
    except KeyError:
        pass


def test_daily_intake():
    portions = {"chicken": 100, "eggs": 100}
    assert daily_intake(portions) == 44.0
    assert daily_intake({}) == 0.0


def test_meets_target():
    assert meets_target(112, 70) is True
    assert meets_target(100, 70) is False
    try:
        meets_target(50, 0)
        assert False
    except ValueError:
        pass


def test_top_sources():
    portions = {"chicken": 200, "lentils": 100, "eggs": 50}
    assert top_sources(portions) == ["chicken", "eggs"]
    try:
        top_sources(portions, 0)
        assert False
    except ValueError:
        pass


def test_deficit():
    assert deficit(112, 70) == 0.0
    assert deficit(62, 70) == 50.0
    try:
        deficit(-1, 70)
        assert False
    except ValueError:
        pass
