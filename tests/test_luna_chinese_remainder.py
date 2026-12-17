"""اختبارات luna_chinese_remainder — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_chinese_remainder import (
        chinese_remainder,
        crt_product,
        smallest_solution,
        verify_solution,
)


def test_crt_classic():
        value = chinese_remainder([2, 3, 2], [3, 5, 7])
        assert value == 23


def test_crt_verify():
        value = chinese_remainder([2, 3], [3, 5])
        assert verify_solution(value, [2, 3], [3, 5]) is True
        assert verify_solution(value, [2, 4], [3, 5]) is False


def test_crt_single():
        assert chinese_remainder([4], [7]) == 4


def test_crt_non_coprime():
        try:
                chinese_remainder([1, 2], [2, 4])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_crt_product():
        assert crt_product([3, 5, 7]) == 105
        assert crt_product([4]) == 4


def test_crt_empty():
        try:
                crt_product([])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_smallest():
        assert smallest_solution([1, 2], [5, 7]) == chinese_remainder([1, 2], [5, 7])
