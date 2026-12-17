"""اختبارات luna_collatz_sequence — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_collatz_sequence import (
    collatz_length,
    collatz_max,
    collatz_sequence,
    collatz_steps_to_power_of_two,
    longest_collatz_below,
)


def test_sequence():
    assert collatz_sequence(1) == [1]
    assert collatz_sequence(2) == [2, 1]
    assert collatz_sequence(3) == [3, 10, 5, 16, 8, 4, 2, 1]


def test_length_max():
    assert collatz_length(27) == 111
    assert collatz_max(3) == 16
    assert collatz_max(1) == 1


def test_power_of_two():
    assert collatz_steps_to_power_of_two(1) == 0
    assert collatz_steps_to_power_of_two(3) == 4
    assert collatz_steps_to_power_of_two(2) == 0


def test_longest_below():
    best_start, best_length = longest_collatz_below(10)
    assert best_start == 9
    assert best_length == 19


def test_bad():
    try:
        collatz_sequence(0)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        collatz_sequence(-5)
        assert False, "expected ValueError"
    except ValueError:
        pass
