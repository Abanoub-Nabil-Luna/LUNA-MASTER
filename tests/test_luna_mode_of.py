"""اختبارات luna_mode_of — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mode_of import (
        frequency_of,
        is_unimodal,
        mode_of,
        modes_all,
        top_frequent,
        value_counts,
)


def test_mode_single():
        assert mode_of([1, 2, 2, 3]) == 2
        assert mode_of(["a", "b", "a"]) == "a"


def test_mode_tie_smallest():
        assert mode_of([3, 3, 1, 1]) == 1


def test_mode_empty():
        try:
                mode_of([])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_modes_all():
        assert modes_all([3, 3, 1, 1]) == [1, 3]
        assert modes_all([5, 5, 5]) == [5]


def test_value_counts():
        out = value_counts(["b", "a", "b"])
        assert out == [("b", 2), ("a", 1)]


def test_frequency_of():
        assert frequency_of([1, 2, 2], 2) == 2
        assert frequency_of([1], 9) == 0


def test_is_unimodal():
        assert is_unimodal([1, 2, 2, 3]) is True
        assert is_unimodal([1, 1, 2, 2]) is False


def test_top_frequent():
        assert top_frequent([1, 1, 2, 2, 3], 1) == [1]
        assert top_frequent([1, 2], 5) == [1, 2]
