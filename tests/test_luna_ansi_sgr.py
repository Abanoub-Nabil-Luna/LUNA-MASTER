"""اختبارات luna_ansi_sgr — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ansi_sgr import (
    RESET,
    attr,
    bg,
    fg,
    has_color,
    rgb_ansi,
    sgr,
    split_segments,
    strip_ansi,
    table_ansi_safe,
    visible_length,
    xterm256,
)


def test_sgr_basic():
    assert sgr([1]) == "\x1b[1m"
    assert sgr([38, 5, 196]) == "\x1b[38;5;196m"


def test_sgr_range_error():
    try:
        sgr([200])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_fg_wraps_and_resets():
    out = fg("red", "hi")
    assert out == "\x1b[31mhi" + RESET
    assert strip_ansi(out) == "hi"
    assert visible_length(out) == 2


def test_bg_and_attr():
    assert strip_ansi(bg("blue", "x")) == "x"
    assert attr("bold", "v") == "\x1b[1mv" + RESET


def test_attr_unknown():
    try:
        attr("sparkle", "x")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_xterm256():
    out = xterm256(196, "hot")
    assert "\x1b[38;5;196m" in out
    assert strip_ansi(out) == "hot"
    try:
        xterm256(999, "x")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rgb_ansi():
    out = rgb_ansi(12, 34, 56, "t")
    assert "\x1b[38;2;12;34;56m" in out
    assert strip_ansi(out) == "t"


def test_strip_ansi_variants():
    assert strip_ansi("\x1b[2Khello\x1b[0m") == "hello"
    assert strip_ansi("plain") == "plain"


def test_has_color():
    assert has_color(fg("red", "x")) is True
    assert has_color("plain") is False


def test_split_segments():
    segs = split_segments(fg("red", "A") + "B")
    assert segs[0] == ("A", [31])
    assert segs[1] == ("B", [])


def test_table_ansi_safe():
    rows = [
        [fg("red", "ab"), "x"],
        ["longer", "yy"],
    ]
    out = table_ansi_safe(rows)
    lines = out.split("\n")
    assert visible_length(lines[0]) == visible_length(lines[1])
    assert strip_ansi(lines[0]).strip() != ""
