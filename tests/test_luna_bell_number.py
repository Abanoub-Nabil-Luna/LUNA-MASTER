"""اختبارات luna_bell_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bell_number import (
    bell_number,
    bell_sequence,
    bell_via_stirling,
    partitions_of_size,
    stirling_second,
)


def test_bell():
    assert bell_number(0) == 1
    assert bell_number(1) == 1
    assert bell_number(3) == 5
    assert bell_number(5) == 52


def test_sequence():
    assert bell_sequence(6) == [1, 1, 2, 5, 15, 52]
    assert bell_sequence(0) == []


def test_stirling():
    assert stirling_second(3, 2) == 3
    assert stirling_second(4, 2) == 7
    assert stirling_second(0, 0) == 1
    assert stirling_second(2, 0) == 0
    assert stirling_second(2, 5) == 0


def test_partitions():
    assert partitions_of_size(3) == [1, 3, 1]
    assert partitions_of_size(0) == []
    assert partitions_of_size(4) == [1, 7, 6, 1]


def test_via_stirling():
    for n in range(6):
        assert bell_via_stirling(n) == bell_number(n)
