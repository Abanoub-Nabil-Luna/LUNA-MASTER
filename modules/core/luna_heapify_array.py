"""luna_heapify_array — بناء الكومة.

كومة صغرى على مصفوفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sift_down(values, start, end):
        "ينزل العنصر في كومة صغرى حتى موضعه."
        root = start
        while True:
                child = 2 * root + 1
                if child > end:
                        break
                if child + 1 <= end and values[child + 1] < values[child]:
                        child += 1
                if values[root] <= values[child]:
                        break
                values[root], values[child] = values[child], values[root]
                root = child
        return values


def heapify(values):
        "يبني كومة صغرى في مكانه."
        values = list(values)
        for start in range(len(values) // 2 - 1, -1, -1):
                sift_down(values, start, len(values) - 1)
        return values


def heapsort(values):
        "ترتيب تصاعدي بكومة صغرى معكوسة."
        heap = heapify(values)
        end = len(heap) - 1
        while end > 0:
                heap[0], heap[end] = heap[end], heap[0]
                end -= 1
                sift_down_max_view(heap, 0, end)
        return heap


def sift_down_max_view(values, start, end):
        "نزلة كومة عظمى (تُستخدم بعد التحويل في الترتيب)."
        root = start
        while True:
                child = 2 * root + 1
                if child > end:
                        break
                if child + 1 <= end and values[child + 1] > values[child]:
                        child += 1
                if values[root] >= values[child]:
                        break
                values[root], values[child] = values[child], values[root]
                root = child
        return values


def heap_sort_desc(values):
        "ترتيب تنازلي بكومة صغرى."
        heap = list(values)
        out = []
        # ترتيب تنازلي: اسحب الأصغر مرارًا.
        import heapq
        heapq.heapify(heap)
        while heap:
                out.append(heapq.heappop(heap))
        return out[::-1]


def is_min_heap(values):
        "هل المصفوفة كومة صغرى؟"
        n = len(values)
        for i in range(n):
                left = 2 * i + 1
                right = 2 * i + 2
                if left < n and values[i] > values[left]:
                        return False
                if right < n and values[i] > values[right]:
                        return False
        return True


__all__ = [
        "heapify", "heapsort", "sift_down", "sift_down_max_view",
        "heap_sort_desc", "is_min_heap",
]
