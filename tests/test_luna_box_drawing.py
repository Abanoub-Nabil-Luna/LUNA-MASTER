"""اختبارات luna_box_drawing — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_box_drawing import (
    STYLES,
    box,
    progress_frame,
    separator,
    table,
    visible_width,
)


def test_visible_width():
    assert visible_width("abc") == 3
    assert visible_width("\x1b[31mred\x1b[0m") == 3
    assert visible_width("") == 0


def test_box_unicode():
    drawn = box("hi", style="unicode")
    lines = drawn.split("\n")
    assert lines[0].startswith("┌")
    assert lines[0].endswith("┐")
    assert "hi" in lines[1]
    assert lines[-1].startswith("└")


def test_box_ascii():
    drawn = box("x", style="ascii")
    assert drawn.split("\n")[0] == "+---+"
    assert "| x |" in drawn


def test_box_multiline():
    drawn = box("a\nbb", style="ascii")
    lines = drawn.split("\n")
    assert len(lines) == 4
    assert "| bb|" in lines[2]


def test_box_title():
    drawn = box("data", style="unicode", title="معلومات")
    assert "معلومات" in drawn
    assert len(drawn.split("\n")) == 6


def test_box_unknown_style():
    try:
        box("x", style="emoji")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_box_width_consistent():
    drawn = box("مرحبا", style="ascii")
    widths = {len(line) for line in drawn.split("\n")}
    assert len(widths) == 1


def test_table_basic():
    drawn = table([["أحمد", 30], ["ليلى", 25]], headers=["اسم", "عمر"])
    lines = drawn.split("\n")
    assert "اسم" in lines[1]
    assert "أحمد" in lines[3]
    widths = {len(line) for line in lines}
    assert len(widths) == 1


def test_table_no_headers():
    drawn = table([[1, 2]])
    assert "|" in drawn


def test_table_empty():
    assert table([]) == ""


def test_table_numbers_right_aligned():
    drawn = table([[1, 200], [300, 4]], align_right_numbers=True)
    assert "  1 " in drawn or "  1" in drawn
    assert "300" in drawn


def test_separator():
    assert separator(5) == "─────"
    assert separator(3, style="ascii") == "---"


def test_progress_frame():
    frame = progress_frame(5, 10, width=10, style="ascii")
    assert "5/10" in frame
    assert "#" * 5 in frame


def test_progress_frame_bad_total():
    try:
        progress_frame(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_styles_present():
    for key in ("unicode", "ascii", "double", "round"):
        assert key in STYLES
