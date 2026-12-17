"""اختبارات luna_string_to_int — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_string_to_int import (
    clamp_int,
    is_integer_text,
    parse_int_strict,
    safe_int,
    string_to_int,
)


def test_atoi():
    assert string_to_int("42") == 42
    assert string_to_int("   -42") == -42
    assert string_to_int("4193 with words") == 4193
    assert string_to_int("words and 987") == 0
    assert string_to_int("-91283472332") == -2147483648
    assert string_to_int("91283472332") == 2147483647
    assert string_to_int("+5") == 5
    assert string_to_int("") == 0


def test_safe():
    assert safe_int("15") == 15
    assert safe_int("abc") is None
    assert safe_int("abc", 0) == 0
    assert safe_int(None, -1) == -1


def test_is_integer():
    assert is_integer_text("123") is True
    assert is_integer_text("-45") is True
    assert is_integer_text("+7") is True
    assert is_integer_text("12a") is False
    assert is_integer_text("") is False


def test_strict():
    assert parse_int_strict(" 77 ") == 77
    try:
        parse_int_strict("x9")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_clamp():
    assert clamp_int(5, 0, 10) == 5
    assert clamp_int(-5, 0, 10) == 0
    assert clamp_int(50, 0, 10) == 10
    try:
        clamp_int(5, 10, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
