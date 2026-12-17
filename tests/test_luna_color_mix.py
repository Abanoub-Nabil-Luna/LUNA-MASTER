"""اختبارات luna_color_mix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_color_mix import (
    darken,
    gradient,
    hex_to_rgb,
    is_dark,
    lighten,
    luminance,
    mix,
    rgb_to_hex,
)


def test_hex_to_rgb():
    assert hex_to_rgb("#ff0000") == (255, 0, 0)
    assert hex_to_rgb("abc") == (170, 187, 204)


def test_hex_to_rgb_bad():
    try:
        hex_to_rgb("#12345")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rgb_to_hex():
    assert rgb_to_hex((255, 0, 0)) == "#ff0000"
    assert rgb_to_hex((0, 0, 0)) == "#000000"


def test_rgb_to_hex_out():
    try:
        rgb_to_hex((300, 0, 0))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_mix_middle():
    assert mix("#000000", "#ffffff", 0.5) == "#808080"


def test_mix_extremes():
    assert mix("#ff0000", "#0000ff", 0.0) == "#ff0000"
    assert mix("#ff0000", "#0000ff", 1.0) == "#0000ff"


def test_gradient():
    out = gradient("#000000", "#ffffff", 3)
    assert out[0] == "#000000"
    assert out[1] == "#808080"
    assert out[2] == "#ffffff"


def test_gradient_bad():
    try:
        gradient("#000000", "#ffffff", 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_lighten_darken():
    assert lighten("#000000", 1.0) == "#ffffff"
    assert darken("#ffffff", 1.0) == "#000000"


def test_luminance():
    assert luminance("#ffffff") == 1.0
    assert luminance("#000000") == 0.0


def test_is_dark():
    assert is_dark("#000000") is True
    assert is_dark("#ffffff") is False
