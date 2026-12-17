"""اختبارات luna_gray_code — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_gray_code import (
    binary_to_gray,
    gray_code,
    gray_sequence_diffs,
    gray_to_binary,
    is_gray_sequence,
)


def test_gray_code():
    assert gray_code(0) == [0]
    assert gray_code(1) == [0, 1]
    assert gray_code(2) == [0, 1, 3, 2]
    assert gray_code(3)[0] == 0 and len(gray_code(3)) == 8


def test_round_trip():
    for value in (0, 1, 2, 7, 15, 100):
        assert gray_to_binary(binary_to_gray(value)) == value


def test_diffs():
    codes = gray_code(2)
    assert gray_sequence_diffs(codes) == [1, 2, 1]
    assert gray_sequence_diffs([]) == []


def test_is_gray():
    assert is_gray_sequence(gray_code(2), 2) is True
    assert is_gray_sequence([0, 1, 2, 3], 2) is False
    assert is_gray_sequence(gray_code(3), 2) is False


def test_bad():
    try:
        gray_code(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        binary_to_gray(-5)
        assert False, "expected ValueError"
    except ValueError:
        pass
