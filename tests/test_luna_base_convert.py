"""اختبارات luna_base_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_base_convert import (
    convert,
    digit_sum_in_base,
    from_base,
    to_base,
    to_binary_octal_hex,
)


def test_to_base():
    assert to_base(255, 16) == "ff"
    assert to_base(8, 2) == "1000"
    assert to_base(0, 2) == "0"
    assert to_base(-10, 2) == "-1010"
    assert to_base(100, 36) == "2s"


def test_from_base():
    assert from_base("ff", 16) == 255
    assert from_base("1000", 2) == 8
    assert from_base("-1010", 2) == -10


def test_round_trip():
    for base in (2, 8, 16, 36):
        for value in (0, 1, 42, 9999):
            assert from_base(to_base(value, base), base) == value


def test_convert():
    assert convert("ff", 16, 2) == "11111111"
    assert convert("1010", 2, 10) == "10"


def test_errors():
    try:
        to_base(5, 1)
        assert False
    except ValueError:
        pass
    try:
        from_base("zz", 10)
        assert False
    except ValueError:
        pass


def test_representations():
    reps = to_binary_octal_hex(64)
    assert reps == {"bin": "1000000", "oct": "100", "hex": "40"}
    assert digit_sum_in_base(255, 16) == 30

