"""اختبارات luna_hamming_weight — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hamming_weight import (
    bits_between,
    hamming_weight,
    hamming_weight_swar,
    is_power_of_two,
    next_power_of_two,
    weights_of,
)


def test_weight():
    assert hamming_weight(0) == 0
    assert hamming_weight(1) == 1
    assert hamming_weight(255) == 8
    assert hamming_weight(0b1011) == 3


def test_agreement():
    for value in (0, 1, 7, 128, 999999):
        assert hamming_weight(value) == hamming_weight_swar(value)


def test_between():
    assert bits_between(0b11110000, 4, 7) == 4
    assert bits_between(0b11110000, 0, 3) == 0
    assert bits_between(0b1010, 1, 3) == 1


def test_power():
    assert is_power_of_two(1) is True
    assert is_power_of_two(64) is True
    assert is_power_of_two(0) is False
    assert is_power_of_two(6) is False


def test_next_power():
    assert next_power_of_two(1) == 1
    assert next_power_of_two(5) == 8
    assert next_power_of_two(64) == 64


def test_weights_list():
    assert weights_of([0, 1, 3, 7]) == [0, 1, 2, 3]
    assert weights_of([]) == []


def test_bad():
    try:
        hamming_weight(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass
