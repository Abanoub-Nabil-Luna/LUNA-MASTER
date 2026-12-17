"""luna_circular_buffer — المخزن الدائري.

طابور بسعة ثابتة مع الكتابة الفوقية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class CircularBuffer:
        "مخزن دائري بسعة ثابتة."

        def __init__(self, capacity):
                capacity = int(capacity)
                if capacity <= 0:
                        raise ValueError("capacity must be positive")
                self._capacity = capacity
                self._items = [None] * capacity
                self._head = 0
                self._size = 0

        def append(self, value):
                "يضيف عنصرًا (كتابة فوق الأقدم عند الامتلاء)."
                index = (self._head + self._size) % self._capacity
                self._items[index] = value
                if self._size < self._capacity:
                        self._size += 1
                else:
                        self._head = (self._head + 1) % self._capacity

        def popleft(self):
                "يزيل ويعيد الأقدم."
                if self._size == 0:
                        raise IndexError("popleft from empty buffer")
                value = self._items[self._head]
                self._items[self._head] = None
                self._head = (self._head + 1) % self._capacity
                self._size -= 1
                return value

        def peek(self):
                "يعيد الأقدم بلا إزالة."
                if self._size == 0:
                        raise IndexError("peek from empty buffer")
                return self._items[self._head]

        def to_list(self):
                "المحتويات من الأقدم للأحدث."
                return [self._items[(self._head + i) % self._capacity] for i in range(self._size)]

        def __len__(self):
                return self._size

        def __bool__(self):
                return self._size > 0


def moving_window_last(values, capacity):
        "آخر capacity عنصر عبر مخزن دائري."
        buffer = CircularBuffer(int(capacity))
        for value in values:
                buffer.append(value)
        return buffer.to_list()


def circular_distance(pos, other, size):
        "المسافة الدائرية بين موضعين في حلقة."
        pos = int(pos) % int(size)
        other = int(other) % int(size)
        size = int(size)
        if size <= 0:
                raise ValueError("size must be positive")
        forward = (other - pos) % size
        backward = (pos - other) % size
        return min(forward, backward)


__all__ = ["CircularBuffer", "moving_window_last", "circular_distance"]
