"""اختبارات luna_super_digit — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_super_digit import (
    digit_root_chain,
    remainder_nine,
    super_digit,
    super_digit_repeated,
    super_digit_text,
)


def test_super_digit():
    assert super_digit(9875) == 2
    assert super_digit(5) == 5
    assert super_digit(0) == 0
    assert super_digit(999) == 9
    assert super_digit(12345) == 6


def test_repeated():
    assert super_digit_repeated(148, 3) == 3
    assert super_digit_repeated(9875, 1) == 2
    assert super_digit_repeated(0, 5) == 0


def test_text():
    assert super_digit_text("9875") == 2
    assert super_digit_text(" 42 ") == 6


def test_text_bad():
    try:
        super_digit_text("12a3")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_nine():
    assert remainder_nine(9875) == 2
    assert remainder_nine(0) == 0
    assert remainder_nine(9) == 9


def test_chain():
    assert digit_root_chain(9875, 1) == [9875]
    assert digit_root_chain(9875, 2) == [9875, 29]
    assert digit_root_chain(5, 3) == [5]
