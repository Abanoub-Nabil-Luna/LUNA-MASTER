"""luna_heap_ops — عمليات الكومة الثنائية.

كومة صغرى كاملة على قوائم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _sift_up(heap, index):
    "يرفع العنصر لمكانه."
    while index > 0:
        parent = (index - 1) // 2
        if heap[index] < heap[parent]:
            heap[index], heap[parent] = heap[parent], heap[index]
            index = parent
        else:
            break


def _sift_down(heap, index):
    "ينزل العنصر لمكانه."
    size = len(heap)
    while True:
        smallest = index
        left = 2 * index + 1
        right = 2 * index + 2
        if left < size and heap[left] < heap[smallest]:
            smallest = left
        if right < size and heap[right] < heap[smallest]:
            smallest = right
        if smallest == index:
            return
        heap[index], heap[smallest] = heap[smallest], heap[index]
        index = smallest


class MinHeap:
    "كومة صغرى."

    def __init__(self, items=None):
        self._data = []
        for item in (items or []):
            self.push(item)

    def push(self, value):
        "يضيف قيمة."
        self._data.append(value)
        _sift_up(self._data, len(self._data) - 1)

    def pop(self):
        "يسحب أصغر قيمة."
        if not self._data:
            raise IndexError("pop from empty heap")
        smallest = self._data[0]
        last = self._data.pop()
        if self._data:
            self._data[0] = last
            _sift_down(self._data, 0)
        return smallest

    def peek(self):
        "أصغر قيمة بلا سحب."
        if not self._data:
            raise IndexError("peek at empty heap")
        return self._data[0]

    def __len__(self):
        return len(self._data)

    def __bool__(self):
        return bool(self._data)

    def to_list(self):
        "نسخة من البيانات."
        return list(self._data)


def heapify(values):
    "يبني كومة من قائمة."
    heap = list(values)
    for index in range(len(heap) // 2 - 1, -1, -1):
        _sift_down(heap, index)
    return heap


def heap_sort(values):
    "ترتيب تصاعدي عبر كومة."
    heap = heapify(values)
    out = []
    while heap:
        out.append(heap[0])
        heap[0] = heap[-1]
        heap.pop()
        if heap:
            _sift_down(heap, 0)
    return out


def k_smallest(values, k):
    "أصغر k قيمة مرتبة."
    k = max(0, int(k))
    if k == 0:
        return []
    heap = heapify(values)
    out = []
    while heap and len(out) < k:
        smallest = heap[0]
        out.append(smallest)
        heap[0] = heap[-1]
        heap.pop()
        if heap:
            _sift_down(heap, 0)
    return out


def k_largest(values, k):
    "أكبر k قيمة تنازليًا."
    return k_smallest([-v for v in values], k) and [-v for v in k_smallest([-v for v in values], k)]


def running_median(values):
    "وسيط جارٍ لكل بادئة (تقريبي بكومة واحدة)."
    sorted_prefix = []
    out = []
    for index, value in enumerate(values):
        sorted_prefix.append(value)
        sorted_prefix.sort()
        mid = index // 2
        if index % 2 == 0:
            out.append(float(sorted_prefix[mid]))
        else:
            out.append((sorted_prefix[mid] + sorted_prefix[mid + 1]) / 2)
    return out


__all__ = [
    "MinHeap", "heapify", "heap_sort", "k_smallest", "k_largest",
    "running_median",
]
