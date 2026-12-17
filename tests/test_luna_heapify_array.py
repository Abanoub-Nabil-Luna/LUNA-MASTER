"""اختبارات luna_heapify_array — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_heapify_array import (
    heap_sort_desc,
    heapify,
    heapsort,
    is_min_heap,
    sift_down,
)


def test_heapify():
    heap = heapify([5, 3, 8, 1, 9])
    assert is_min_heap(heap) is True
    assert heap[0] == 1


def test_heapify_empty():
    assert heapify([]) == []
    assert is_min_heap(heapify([2, 1])) is True


def test_heapsort():
    assert heapsort([5, 3, 8, 1, 9]) == [1, 3, 5, 8, 9]
    assert heapsort([]) == []
    assert heapsort([2]) == [2]


def test_desc():
    assert heap_sort_desc([5, 3, 8, 1]) == [8, 5, 3, 1]
    assert heap_sort_desc([]) == []


def test_sift_down():
    values = [9, 1, 3]
    sift_down(values, 0, 2)
    assert values[0] == 1


def test_not_heap():
    assert is_min_heap([9, 1, 3]) is False
    assert is_min_heap([1, 2, 3]) is True
