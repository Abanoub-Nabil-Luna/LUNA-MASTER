"""اختبارات luna_color_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_color_convert import (
    complement_rgb,
    cmyk_to_rgb,
    hsl_to_rgb,
    hsv_to_rgb,
    int_to_rgb,
    rgb_to_cmyk,
    rgb_to_gray,
    rgb_to_hsl,
    rgb_to_hsv,
    rgb_to_int,
    rotate_hue,
)


def test_rgb_to_hsl_gray():
    h, s, l = rgb_to_hsl(128, 128, 128)
    assert s == 0.0
    assert abs(l - 0.502) < 0.01


def test_rgb_to_hsl_red():
    h, s, l = rgb_to_hsl(255, 0, 0)
    assert h == 0.0
    assert s == 1.0
    assert l == 0.5


def test_hsl_to_rgb_roundtrip():
    for rgb in [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)]:
        hsl = rgb_to_hsl(*rgb)
        back = hsl_to_rgb(*hsl)
        assert all(abs(a - b) <= 1 for a, b in zip(rgb, back))


def test_hsl_bad_range():
    try:
        hsl_to_rgb(0, 1.5, 0.5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rgb_to_hsv_red():
    h, s, v = rgb_to_hsv(255, 0, 0)
    assert h == 0.0 and s == 1.0 and v == 1.0


def test_hsv_to_rgb_roundtrip():
    for rgb in [(255, 128, 0), (0, 255, 128)]:
        hsv = rgb_to_hsv(*rgb)
        back = hsv_to_rgb(*hsv)
        assert all(abs(a - b) <= 1 for a, b in zip(rgb, back))


def test_rgb_to_cmyk_white():
    assert rgb_to_cmyk(255, 255, 255) == (0.0, 0.0, 0.0, 0.0)


def test_rgb_to_cmyk_black():
    assert rgb_to_cmyk(0, 0, 0) == (0.0, 0.0, 0.0, 1.0)


def test_cmyk_roundtrip():
    back = cmyk_to_rgb(*rgb_to_cmyk(200, 30, 100))
    assert all(abs(a - b) <= 1 for a, b in zip((200, 30, 100), back))


def test_cmyk_bad():
    try:
        cmyk_to_rgb(2, 0, 0, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_gray():
    assert rgb_to_gray(255, 255, 255) == 255
    assert rgb_to_gray(0, 0, 0) == 0


def test_complement():
    r, g, b = complement_rgb(255, 0, 0)
    assert g > 200 and r < 50


def test_rotate_hue_zero():
    back = rotate_hue(10, 20, 30, 0)
    assert all(abs(a - b) <= 1 for a, b in zip((10, 20, 30), back))


def test_int_packing():
    assert rgb_to_int(255, 0, 0) == 0xFF0000
    assert int_to_rgb(0xFF0000) == (255, 0, 0)


def test_int_roundtrip():
    assert int_to_rgb(rgb_to_int(12, 200, 45)) == (12, 200, 45)


def test_int_bad():
    try:
        int_to_rgb(1 << 24)
        assert False, "expected ValueError"
    except ValueError:
        pass
