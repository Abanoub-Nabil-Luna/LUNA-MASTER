"""اختبارات luna_spice_guide — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_spice_guide import (
    blend_heat,
    blend_verdict,
    heat_level,
    mild_blend,
    tone_down,
)


def test_heat_level():
    assert heat_level("cayenne") == 9
    assert heat_level("turmeric") == 0
    try:
        heat_level("wasabi")
        assert False
    except KeyError:
        pass


def test_mild_blend():
    assert mild_blend(["cumin", "paprika"]) == 1
    assert mild_blend(["cayenne"]) == 9
    try:
        mild_blend([])
        assert False
    except ValueError:
        pass


def test_blend_heat():
    assert blend_heat(["cumin", "paprika"]) == 1.5
    assert blend_heat(["turmeric"]) == 0.0
    try:
        blend_heat([])
        assert False
    except ValueError:
        pass


def test_blend_verdict():
    assert blend_verdict(["turmeric", "paprika"]) == "mild"
    assert blend_verdict(["cumin", "black_pepper"]) == "medium"
    assert blend_verdict(["cayenne", "chili_flakes"]) == "hot"


def test_tone_down():
    out = tone_down(["cayenne", "paprika", "cumin"])
    assert out == ["paprika", "cumin"]
    try:
        tone_down([])
        assert False
    except ValueError:
        pass
