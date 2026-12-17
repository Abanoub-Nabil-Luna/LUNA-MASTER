"""اختبارات luna_armstrong_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_armstrong_number import (
    armstrong_up_to,
    digit_power_sum,
    is_armstrong,
    is_disarium,
    is_narcissistic_base,
)


def test_armstrong():
    assert is_armstrong(153) is True
    assert is_armstrong(370) is True
    assert is_armstrong(371) is True
    assert is_armstrong(407) is True
    assert is_armstrong(154) is False
    assert is_armstrong(0) is True
    assert is_armstrong(5) is True
    assert is_armstrong(10) is False


def test_up_to():
    assert armstrong_up_to(500) == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 153, 370, 371, 407]
    assert armstrong_up_to(0) == []
    assert armstrong_up_to(10) == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]


def test_power_sum():
    assert digit_power_sum(123, 2) == 14
    assert digit_power_sum(999, 1) == 27
    assert digit_power_sum(0, 3) == 0


def test_disarium():
    assert is_disarium(89) is True
    assert is_disarium(135) is True
    assert is_disarium(80) is False


def test_base():
    assert is_narcissistic_base(1, 2) is True
    assert is_narcissistic_base(0, 2) is True
    assert is_narcissistic_base(8, 2) is False
    assert is_narcissistic_base(10, 10) is False


def test_bad():
    try:
        digit_power_sum(5, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        is_narcissistic_base(5, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass
