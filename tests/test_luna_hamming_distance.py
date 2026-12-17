"""اختبارات luna_hamming_distance — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hamming_distance import (
    can_correct,
    can_detect,
    check_parity,
    compare_fixed_width,
    corrected_errors,
    hamming,
    hamming_bits,
    int_hamming,
    parity_bit,
    with_parity,
)


def test_hamming_basic():
    assert hamming("karolin", "kathrin") == 3
    assert hamming("1011101", "1001001") == 2
    assert hamming("abc", "abc") == 0


def test_hamming_length_mismatch():
    try:
        hamming("abc", "ab")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_hamming_bits_binary_only():
    assert hamming_bits("1010", "0110") == 2
    try:
        hamming_bits("10a0", "0110")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_int_hamming():
    assert int_hamming(0, 0) == 0
    assert int_hamming(0b1010, 0b0110) == 2
    assert int_hamming(1, 0) == 1
    assert int_hamming(255, 0) == 8


def test_int_hamming_negative():
    try:
        int_hamming(-1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_parity_bit():
    assert parity_bit("1011") == 1
    assert parity_bit("1001") == 0
    assert parity_bit("0000") == 0


def test_parity_invalid():
    try:
        parity_bit("12")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_with_parity_roundtrip():
    coded = with_parity("1011")
    assert coded == "10111"
    assert check_parity(coded) is True


def test_check_parity_detects_corruption():
    coded = with_parity("1011")
    corrupted = "11111"
    assert check_parity(corrupted) is False


def test_check_parity_too_short():
    try:
        check_parity("1")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_corrected_errors():
    assert corrected_errors("sent", "sent") == 0
    assert corrected_errors("sent", "sENT") == 3


def test_can_detect():
    assert can_detect(1) == 2
    assert can_detect(2) == 3


def test_can_correct():
    assert can_correct(0) == 1
    assert can_correct(1) == 3


def test_can_detect_invalid():
    try:
        can_detect(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_compare_fixed_width():
    assert compare_fixed_width("42", "52", 4) == 1
    assert compare_fixed_width("7", "7", 3) == 0
