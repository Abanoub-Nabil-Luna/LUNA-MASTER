"""luna_queue_ops — طوابير FIFO ودائرية وثنائية.

بنى داخل الذاكرة بلا خيوط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

from collections import deque as _deque


class Queue:
    "طابور FIFO."

    def __init__(self):
        self._items = _deque()

    def enqueue(self, item):
        "يدخل عنصرًا."
        self._items.append(item)

    def dequeue(self):
        "يخرج أول عنصر."
        if not self._items:
            raise ValueError("queue empty")
        return self._items.popleft()

    def front(self):
        "ينظر للأمام."
        if not self._items:
            return None
        return self._items[0]

    def size(self):
        "الحجم."
        return len(self._items)

    def is_empty(self):
        "هل فارغ؟"
        return not self._items

    def to_list(self):
        "نسخة قائمة."
        return list(self._items)


class CircularQueue:
    "طابور دائري بسعة ثابتة."

    def __init__(self, capacity):
        capacity = int(capacity)
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._buffer = [None] * capacity
        self._capacity = capacity
        self._head = 0
        self._count = 0

    def enqueue(self, item):
        "يدخل؛ يرفع إن امتلأ."
        if self._count == self._capacity:
            raise ValueError("queue full")
        tail = (self._head + self._count) % self._capacity
        self._buffer[tail] = item
        self._count += 1

    def dequeue(self):
        "يخرج؛ يرفع إن فارغ."
        if self._count == 0:
            raise ValueError("queue empty")
        item = self._buffer[self._head]
        self._buffer[self._head] = None
        self._head = (self._head + 1) % self._capacity
        self._count -= 1
        return item

    def is_full(self):
        "هل ممتلئ؟"
        return self._count == self._capacity

    def is_empty(self):
        "هل فارغ؟"
        return self._count == 0

    def size(self):
        "الحجم الحالي."
        return self._count

    def capacity(self):
        "السعة."
        return self._capacity


class Deque:
    "طابور ثنائي النهاية."

    def __init__(self):
        self._items = _deque()

    def push_front(self, item):
        "يدفع للأمام."
        self._items.appendleft(item)

    def push_back(self, item):
        "يدفع للخلف."
        self._items.append(item)

    def pop_front(self):
        "يسحب من الأمام."
        if not self._items:
            raise ValueError("deque empty")
        return self._items.popleft()

    def pop_back(self):
        "يسحب من الخلف."
        if not self._items:
            raise ValueError("deque empty")
        return self._items.pop()

    def peek_front(self):
        "ينظر للأمام."
        return self._items[0] if self._items else None

    def peek_back(self):
        "ينظر للخلف."
        return self._items[-1] if self._items else None

    def size(self):
        "الحجم."
        return len(self._items)


def sliding_window_max(values, window):
    "أقصى كل نافذة منزلقة (بمكدس ديك)."
    window = int(window)
    if window <= 0:
        raise ValueError("window must be positive")
    values = list(values)
    if window > len(values) and values:
        raise ValueError("window larger than data")
    window = min(window, len(values)) if values else window
    dq = _deque()
    out = []
    for index, value in enumerate(values):
        while dq and values[dq[-1]] <= value:
            dq.pop()
        dq.append(index)
        if dq[0] <= index - window:
            dq.popleft()
        if index >= window - 1:
            out.append(values[dq[0]])
    return out


def josephus_survivor(total, step):
    "الناجي في مسألة جوزيفوس (1-based)."
    total = int(total)
    step = int(step)
    if total < 1 or step < 1:
        raise ValueError("bad josephus args")
    queue = Queue()
    for person in range(1, total + 1):
        queue.enqueue(person)
    alive = total
    count = 0
    while alive > 1:
        current = queue.dequeue()
        count += 1
        if count % step != 0:
            queue.enqueue(current)
        else:
            alive -= 1
    return queue.dequeue()


def queue_from_list(values):
    "يبني طابورًا من قائمة."
    q = Queue()
    for value in values:
        q.enqueue(value)
    return q


__all__ = [
    "Queue", "CircularQueue", "Deque", "sliding_window_max",
    "josephus_survivor", "queue_from_list",
]
