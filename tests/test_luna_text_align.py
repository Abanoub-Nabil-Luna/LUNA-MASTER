"""اختبارات luna_text_align — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_text_align import (
        align_block,
        align_center,
        align_justify,
        align_left,
        align_right,
        pad_number,
)


def test_align_left():
        assert align_left("ab", 5) == "ab   "
        assert align_left("abcdef", 3) == "abc"


def test_align_right():
        assert align_right("ab", 5) == "   ab"
        assert align_right("abcdef", 4) == "abcd"


def test_align_center():
        assert align_center("ab", 5) == " ab  "
        assert align_center("ab", 6) == "  ab  "


def test_align_justify():
        assert align_justify("aa bb", 6) == "aa   bb"
        assert align_justify("one two three", 13) == "one two three"
        assert align_justify("one", 5) == "one  "


def test_align_block():
        out = align_block(["a", "bb"], 3, mode="right")
        assert out == ["  a", " bb"]


def test_align_block_bad():
        try:
                align_block(["a"], 3, mode="diagonal")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_pad_number():
        assert pad_number(7, 3) == "007"
        assert pad_number(42, 2) == "42"
