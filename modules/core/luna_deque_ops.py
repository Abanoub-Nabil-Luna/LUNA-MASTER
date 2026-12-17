"""luna_deque_ops — عمليات الطابور المزدوج.

أدوات على deque قياسي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


class DequeOps:
        "غلاف عمليات فوق deque قياسي."

        def __init__(self, items=None):
                self.items = deque(items or [])

        def push_front(self, value):
                "يدفع للمنزل الأمامي."
                self.items.appendleft(value)

        def push_back(self, value):
                "يدفع للنهاية."
                self.items.append(value)

        def pop_front(self):
                "يسحب من الأمام."
                if not self.items:
                        raise IndexError("empty deque")
                return self.items.popleft()

        def pop_back(self):
                "يسحب من النهاية."
                if not self.items:
                        raise IndexError("empty deque")
                return self.items.pop()

        def peek_front(self):
                "يلقي نظرة على الأمام."
                if not self.items:
                        return None
                return self.items[0]

        def peek_back(self):
                "يلقي نظرة على النهاية."
                if not self.items:
                        return None
                return self.items[-1]

        def rotate(self, steps):
                "يدوّر الطابور."
                self.items.rotate(int(steps))

        def __len__(self):
                return len(self.items)

        def to_list(self):
                "نسخة قائمة."
                return list(self.items)


def sliding_max(values, window):
        "أقصى كل نافذة بخوارزمية خطية."
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        dq = deque()
        out = []
        for index, value in enumerate(values):
                while dq and dq[0] <= index - window:
                        dq.popleft()
                while dq and values[dq[-1]] <= value:
                        dq.pop()
                dq.append(index)
                if index >= window - 1:
                        out.append(values[dq[0]])
        return out


def sliding_min(values, window):
        "أدنى كل نافذة بخوارزمية خطية."
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        dq = deque()
        out = []
        for index, value in enumerate(values):
                while dq and dq[0] <= index - window:
                        dq.popleft()
                while dq and values[dq[-1]] >= value:
                        dq.pop()
                dq.append(index)
                if index >= window - 1:
                        out.append(values[dq[0]])
        return out


def palindrome_via_deque(text):
        "فحص متناظر عبر deque."
        dq = deque(str(text).lower())
        while len(dq) > 1:
                if dq.popleft() != dq.pop():
                        return False
        return True


__all__ = [
        "DequeOps", "sliding_max", "sliding_min", "palindrome_via_deque",
]
