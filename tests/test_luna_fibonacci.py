"""اختبارات luna_fibonacci — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fibonacci import (
    index_of,
    is_fibonacci,
    lucas,
    memo_fib,
    nth,
    ratio_approx,
    sequence,
    sum_even,
    up_to,
    zeckendorf,
)


def test_sequence():
    assert sequence(8) == [0, 1, 1, 2, 3, 5, 8, 13]
    assert sequence(0) == []
    assert sequence(1) == [0]


def test_sequence_negative():
    try:
        sequence(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_nth():
    assert nth(0) == 0
    assert nth(1) == 1
    assert nth(10) == 55
    assert nth(20) == 6765


def test_up_to():
    assert up_to(20) == [0, 1, 1, 2, 3, 5, 8, 13]
    assert up_to(1) == [0, 1, 1]
    assert up_to(0) == [0]


def test_is_fibonacci():
    for value in (0, 1, 2, 3, 5, 8, 13, 21, 55):
        assert is_fibonacci(value) is True
    for value in (4, 6, 7, 9, 10, 100):
        assert is_fibonacci(value) is False


def test_index_of():
    assert index_of(0) == 0
    assert index_of(55) == 10
    assert index_of(4) is None


def test_index_of_negative():
    try:
        index_of(-3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_lucas():
    assert lucas(7) == [2, 1, 3, 4, 7, 11, 18]


def test_zeckendorf():
    assert zeckendorf(100) == [89, 8, 3]
    assert zeckendorf(1) == [1]
    assert sum(zeckendorf(50)) == 50


def test_zeckendorf_invalid():
    try:
        zeckendorf(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ratio_approx():
    out = ratio_approx(20)
    assert abs(out - 1.618034) < 0.0001


def test_ratio_bad_index():
    try:
        ratio_approx(1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sum_even():
    assert sum_even(10) == 10
    assert sum_even(35) == 44


def test_memo_matches_nth():
    for i in range(15):
        assert memo_fib(i) == nth(i)
