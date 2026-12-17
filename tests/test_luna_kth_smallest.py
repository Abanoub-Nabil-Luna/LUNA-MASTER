"""اختبارات luna_kth_smallest — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_kth_smallest import (
    k_largest,
    k_smallest,
    kth_largest,
    kth_smallest,
    kth_smallest_stream,
    quickselect_kth,
)


def test_kth():
    assert kth_smallest([7, 10, 4, 3, 20, 15], 3) == 7
    assert kth_smallest([1], 1) == 1
    assert kth_largest([7, 10, 4, 3, 20, 15], 3) == 10


def test_kth_bad():
    try:
        kth_smallest([1], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        kth_smallest([1], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_k_lists():
    assert k_smallest([5, 3, 8, 1], 2) == [1, 3]
    assert k_largest([5, 3, 8, 1], 2) == [8, 5]
    assert k_smallest([1], 0) == []


def test_stream():
    assert kth_smallest_stream([3, 1, 2], [1, 2, 3, 9]) == [1, 2, 3, None]
    assert kth_smallest_stream([], [1]) == [None]


def test_quickselect():
    values = [7, 10, 4, 3, 20, 15]
    for k in range(1, 7):
        assert quickselect_kth(list(values), k) == sorted(values)[k - 1]


def test_quickselect_bad():
    try:
        quickselect_kth([1], 2)
        assert False, "expected ValueError"
    except ValueError:
        pass
