"""اختبارات luna_continued_fraction — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_continued_fraction import (
        continued_to_fraction,
        convergents_of,
        decimal_to_fraction,
        fraction_to_continued,
        fraction_value,
        simplify_fraction,
)


def test_fraction_to_continued():
        assert fraction_to_continued(415, 93) == [4, 2, 6, 7]
        assert fraction_to_continued(3, 1) == [3]


def test_fraction_zero_denominator():
        try:
                fraction_to_continued(1, 0)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_continued_to_fraction():
        assert continued_to_fraction([4, 2, 6, 7]) == (415, 93)
        assert continued_to_fraction([3]) == (3, 1)


def test_simplify():
        assert simplify_fraction(6, 8) == (3, 4)
        assert simplify_fraction(2, -4) == (-1, 2)


def test_fraction_value():
        assert fraction_value(1, 3) == 0.333333
        assert fraction_value(2, 4) == 0.5


def test_decimal_to_fraction():
        num, den = decimal_to_fraction(0.75)
        assert (num, den) == (3, 4)


def test_convergents():
        out = convergents_of(415, 93, 3)
        assert out[0] == (4, 1)
        assert out[1] == (9, 2)
