"""اختبارات luna_heap_k_largest — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_heap_k_largest import (
    MaxHeap,
    MinHeap,
    k_largest_heap,
    k_smallest_heap,
    kth_largest_heap,
)


def test_k_largest():
    assert k_largest_heap([3, 1, 5, 12, 2, 11], 3) == [12, 11, 5]
    assert k_largest_heap([1], 0) == []
    assert k_largest_heap([], 0) == []


def test_k_smallest():
    assert k_smallest_heap([3, 1, 5, 12, 2, 11], 3) == [1, 2, 3]
    assert k_smallest_heap([7], 1) == [7]


def test_kth():
    assert kth_largest_heap([3, 2, 1, 5, 6, 4], 2) == 5
    assert kth_largest_heap([], 0) is None


def test_bad_k():
    try:
        k_largest_heap([1, 2], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_heaps():
    heap = MinHeap([3, 1])
    heap.push(0)
    assert heap.pop() == 0
    assert heap.pop() == 1
    assert len(heap) == 1

    max_heap = MaxHeap([3, 1])
    max_heap.push(9)
    assert max_heap.pop() == 9
    assert max_heap.peek() == 3


def test_heap_empty():
    try:
        MinHeap().pop()
        assert False, "expected IndexError"
    except IndexError:
        pass
    try:
        MaxHeap().peek()
        assert False, "expected IndexError"
    except IndexError:
        pass
