"""luna_priority_queue — طابور أولوية بكومة ثنائية يدوية.

أصغر أولوية أولًا (min-heap). مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class PriorityQueue:
    "كومة صغرى: أولوية أصغر = أسبق."

    def __init__(self):
        self._heap = []

    def _sift_up(self, index):
        "يرفع العنصر لمكانه."
        while index > 0:
            parent = (index - 1) // 2
            if self._heap[index][0] < self._heap[parent][0]:
                self._heap[index], self._heap[parent] = self._heap[parent], self._heap[index]
                index = parent
            else:
                break

    def _sift_down(self, index):
        "ينزل العنصر لمكانه."
        size = len(self._heap)
        while True:
            smallest = index
            left = 2 * index + 1
            right = 2 * index + 2
            if left < size and self._heap[left][0] < self._heap[smallest][0]:
                smallest = left
            if right < size and self._heap[right][0] < self._heap[smallest][0]:
                smallest = right
            if smallest == index:
                break
            self._heap[index], self._heap[smallest] = self._heap[smallest], self._heap[index]
            index = smallest

    def push(self, priority, item):
        "يضيف عنصرًا بأولوية."
        entry = (priority, item)
        self._heap.append(entry)
        self._sift_up(len(self._heap) - 1)
        return entry

    def pop(self):
        "يسحب الأعلى أولوية."
        if not self._heap:
            raise ValueError("queue empty")
        root = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._sift_down(0)
        return root

    def peek(self):
        "ينظر دون سحب."
        if not self._heap:
            return None
        return self._heap[0]

    def size(self):
        "الحجم."
        return len(self._heap)

    def is_empty(self):
        "هل فارغ؟"
        return not self._heap

    def to_sorted_list(self):
        "يفرغه مرتبًا (يدمّر الكومة)."
        out = []
        while not self.is_empty():
            out.append(self.pop())
        return out


def heapsort(values):
    "ترتيب بكومة يدوية."
    pq = PriorityQueue()
    for value in values:
        pq.push(value, value)
    return [item for _, item in pq.to_sorted_list()]


def k_smallest(values, k):
    "أصغر k قيمة."
    k = int(k)
    if k < 0:
        raise ValueError("bad k")
    pq = PriorityQueue()
    for value in values:
        pq.push(value, value)
    out = []
    while not pq.is_empty() and len(out) < k:
        out.append(pq.pop()[1])
    return out


def merge_sorted_lists(lists):
    "يدمج قوائم مرتبة بطابور أولوية."
    pq = PriorityQueue()
    for list_index, values in enumerate(lists):
        iterator = iter(values)
        first = next(iterator, None)
        if first is not None:
            pq.push(first, (list_index, iterator, first))
    out = []
    while not pq.is_empty():
        priority, (list_index, iterator, _) = pq.pop()
        out.append(priority)
        nxt = next(iterator, None)
        if nxt is not None:
            pq.push(nxt, (list_index, iterator, nxt))
    return out


def task_scheduler(tasks, slots):
    "يرتب مهامًا بأولويات ويرجع ترتيب تنفيذ حتى عدد فتحات."
    tasks = list(tasks)
    pq = PriorityQueue()
    for index, (priority, name) in enumerate(tasks):
        pq.push((priority, index), name)
    out = []
    while not pq.is_empty() and len(out) < int(slots):
        out.append(pq.pop()[1])
    return out


__all__ = [
    "PriorityQueue", "heapsort", "k_smallest", "merge_sorted_lists",
    "task_scheduler",
]
