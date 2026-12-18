"""اختبارات luna_salad_builder — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_salad_builder import (
    crunch_factor,
    lighter_version,
    protein_check,
    salad_calories,
    with_dressing,
)


def test_salad_calories():
    out = salad_calories(["lettuce", "tomato"])
    assert out == 37
    assert salad_calories([]) == 0
    try:
        salad_calories(["candy"])
        assert False
    except KeyError:
        pass


def test_with_dressing():
    base = salad_calories(["lettuce"])
    assert with_dressing(["lettuce"], "lemon") == base + 5
    assert with_dressing(["lettuce"], "ranch") == base + 130
    try:
        with_dressing(["lettuce"], "caesar")
        assert False
    except KeyError:
        pass


def test_protein_check():
    assert protein_check(["feta", "lettuce"]) is True
    assert protein_check(["lettuce", "tomato"]) is False
    assert protein_check([]) is False


def test_crunch_factor():
    assert crunch_factor(["croutons", "cucumber"]) == 2
    assert crunch_factor(["lettuce"]) == 0


def test_lighter_version():
    out = lighter_version(["lettuce", "feta"])
    assert out == ["lettuce"]
    assert lighter_version(["lettuce"]) == ["lettuce"]
    assert lighter_version([]) == []
