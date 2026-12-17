"""اختبارات luna_hex_color — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hex_color import (
    darken,
    from_rgb,
    from_rgba,
    grayscale,
    is_dark,
    lighten,
    mix,
    name_of,
    normalize_hex,
    palette_variants,
    shorten_hex,
    to_rgb,
    to_rgba,
    with_hash,
)


def test_normalize_3digit():
    assert normalize_hex("#abc") == "AABBCC"


def test_normalize_6digit():
    assert normalize_hex("ff8800") == "FF8800"


def test_normalize_named():
    assert normalize_hex("red") == "FF0000"


def test_normalize_bad():
    for bad in ["", "#12", "zzzzzz", "#12345"]:
        try:
            normalize_hex(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_to_rgb():
    assert to_rgb("#FF0000") == (255, 0, 0)
    assert to_rgb("00ff00") == (0, 255, 0)


def test_to_rgba():
    assert to_rgba("#FF0000FF")[3] == 1.0
    assert to_rgba("#FF000080")[3] == 0.502


def test_from_rgb():
    assert from_rgb(255, 0, 0) == "FF0000"


def test_from_rgb_bad():
    try:
        from_rgb(300, 0, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_rgba():
    assert from_rgba(0, 0, 0, 0.5) == "00000080"


def test_with_hash():
    assert with_hash("FF0000") == "#FF0000"


def test_shorten_hex():
    assert shorten_hex("FFFFFF") == "FFF"
    assert shorten_hex("FF8800") == "FF8800"


def test_name_of():
    assert name_of("FF0000") == "red"
    assert name_of("ABC123") is None


def test_lighten():
    assert lighten("000000", 1.0) == "FFFFFF"
    assert lighten("808080", 0.0) == "808080"


def test_darken():
    assert darken("FFFFFF", 1.0) == "000000"
    assert darken("808080", 0.5) == "404040"


def test_mix():
    assert mix("000000", "FFFFFF", 0.5) == "808080"


def test_grayscale():
    assert grayscale("FFFFFF") == "FFFFFF"
    assert grayscale("000000") == "000000"


def test_is_dark():
    assert is_dark("000000") is True
    assert is_dark("FFFFFF") is False


def test_palette_variants():
    out = palette_variants("000000", count=3)
    assert len(out) == 3
    assert out[0] == "FFFFFF"
