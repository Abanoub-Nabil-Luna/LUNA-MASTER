"""اختبارات luna_color_hex — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_color_hex import (
    clamp,
    contrast_ratio,
    hsl_to_hex,
    hsl_to_rgb,
    hex_to_hsl,
    is_dark,
    luminance,
    mix,
    parse_hex,
    readable_text_color,
    rgb_to_hsl,
    to_hex,
)


def test_parse_hex():
    assert parse_hex("#FF0000") == (255, 0, 0)
    assert parse_hex("f00") == (255, 0, 0)
    assert parse_hex("#00ff00") == (0, 255, 0)


def test_parse_hex_invalid():
    for bad in ["", "#12", "#12345", "zzz", "##"]:
        try:
            parse_hex(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_to_hex():
    assert to_hex(255, 0, 0) == "#FF0000"
    assert to_hex(0, 0, 0) == "#000000"


def test_to_hex_range_error():
    try:
        to_hex(256, 0, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_clamp():
    assert clamp(300) == 255
    assert clamp(-5) == 0
    assert clamp(128) == 128


def test_mix():
    assert mix("#000000", "#FFFFFF", 0.5) == "#808080"
    assert mix("#FF0000", "#0000FF", 0.0) == "#FF0000"
    assert mix("#FF0000", "#0000FF", 1.0) == "#0000FF"


def test_mix_weight_error():
    try:
        mix("#000000", "#FFFFFF", 2.0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rgb_hsl_roundtrip():
    for rgb in [(255, 0, 0), (0, 128, 255), (10, 200, 30), (128, 128, 128)]:
        h, s, l = rgb_to_hsl(*rgb)
        back = hsl_to_rgb(h, s, l)
        assert all(abs(back[i] - rgb[i]) <= 2 for i in range(3)), (rgb, back)


def test_rgb_to_hsl_primary():
    assert rgb_to_hsl(255, 0, 0)[0] == 0.0
    assert rgb_to_hsl(255, 0, 0)[2] == 50.0


def test_hsl_to_rgb_error():
    try:
        hsl_to_rgb(0, 150, 50)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_hex_hsl_helpers():
    assert hex_to_hsl("#FF0000")[0] == 0.0
    assert hsl_to_hex(120, 100, 50) == "#00FF00"


def test_luminance_and_contrast():
    assert luminance("#000000") == 0.0
    assert luminance("#FFFFFF") == 1.0
    assert contrast_ratio("#000000", "#FFFFFF") == 21.0


def test_is_dark_and_readable():
    assert is_dark("#000000") is True
    assert is_dark("#FFFFFF") is False
    assert readable_text_color("#111111") == "#FFFFFF"
    assert readable_text_color("#EEEEEE") == "#1A1A1A"
