"""اختبارات luna_heap_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_heap_ops import (
    MinHeap,
    heap_sort,
    heapify,
    k_largest,
    k_smallest,
    running_median,
)


def test_push_peek():
    heap = MinHeap()
    heap.push(3)
    heap.push(1)
    heap.push(2)
    assert heap.peek() == 1
    assert len(heap) == 3


def test_pop_order():
    heap = MinHeap([5, 3, 8, 1])
    out = []
    while heap:
        out.append(heap.pop())
    assert out == [1, 3, 5, 8]


def test_pop_empty():
    heap = MinHeap()
    try:
        heap.pop()
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_peek_empty():
    heap = MinHeap()
    try:
        heap.peek()
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_heapify():
    assert heapify([3, 1, 2])[0] == 1


def test_heap_sort():
    assert heap_sort([5, 2, 9, 1]) == [1, 2, 5, 9]
    assert heap_sort([]) == []
    assert heap_sort([2]) == [2]


def test_k_smallest():
    assert k_smallest([9, 4, 7, 1, -2], 3) == [-2, 1, 4]
    assert k_smallest([1, 2], 0) == []
    assert k_smallest([1, 2], 10) == [1, 2]


def test_k_largest():
    assert k_largest([9, 4, 7, 1], 2) == [9, 7]


def test_running_median_odd():
    out = running_median([5, 1, 3])
    assert out[0] == 5.0
    assert out[1] == 3.0
    assert out[2] == 3.0


def test_running_median_even():
    out = running_median([2, 4])
    assert out[1] == 3.0
