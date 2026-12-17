"""luna_heap_k_largest — كومة لأكبر k.

أكبر وأصغر عبر كومة ثنائية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def k_largest_heap(values, k):
        "أكبر k عنصرًا بكومة صغيرة."
        values = [int(v) for v in values]
        k = int(k)
        if k < 0 or k > len(values):
                raise ValueError("k out of range")
        if k == 0:
                return []
        heap = values[:k]
        heapq.heapify(heap)
        for value in values[k:]:
                if value > heap[0]:
                        heapq.heapreplace(heap, value)
        return sorted(heap, reverse=True)


def k_smallest_heap(values, k):
        "أصغر k عنصرًا بكومة كبيرة سالبة."
        values = [int(v) for v in values]
        k = int(k)
        if k < 0 or k > len(values):
                raise ValueError("k out of range")
        if k == 0:
                return []
        heap = [-v for v in values[:k]]
        heapq.heapify(heap)
        for value in values[k:]:
                if -value > heap[0]:
                        heapq.heapreplace(heap, -value)
        return sorted(-v for v in heap)


def kth_largest_heap(values, k):
        "العنصر الكبير رقم k بكومة."
        result = k_largest_heap(values, k)
        return result[-1] if result else None


class MinHeap:
        "كومة صغرى مبسطة."

        def __init__(self, values=None):
                self._heap = list(values or [])
                heapq.heapify(self._heap)

        def push(self, value):
                heapq.heappush(self._heap, value)

        def pop(self):
                if not self._heap:
                        raise IndexError("pop from empty heap")
                return heapq.heappop(self._heap)

        def peek(self):
                if not self._heap:
                        raise IndexError("peek from empty heap")
                return self._heap[0]

        def __len__(self):
                return len(self._heap)


class MaxHeap:
        "كومة عظمى مبسطة بالسالب."

        def __init__(self, values=None):
                self._heap = [-v for v in (values or [])]
                heapq.heapify(self._heap)

        def push(self, value):
                heapq.heappush(self._heap, -value)

        def pop(self):
                if not self._heap:
                        raise IndexError("pop from empty heap")
                return -heapq.heappop(self._heap)

        def peek(self):
                if not self._heap:
                        raise IndexError("peek from empty heap")
                return -self._heap[0]

        def __len__(self):
                return len(self._heap)


__all__ = [
        "k_largest_heap", "k_smallest_heap", "kth_largest_heap",
        "MinHeap", "MaxHeap",
]
