"""luna_min_deque_queue — طابور الأدنى.

طابور ثنائي الأطراف بأدنى. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


class MinDeque:
        "طابور يدعم الأدنى في O(1) متوسطًا."

        def __init__(self):
                self.items = deque()
                self.mins = deque()

        def push_back(self, value):
                "يدفع للنهاية."
                self.items.append(value)
                while self.mins and self.mins[-1] > value:
                        self.mins.pop()
                self.mins.append(value)

        def push_front(self, value):
                "يدفع للأمام."
                self.items.appendleft(value)
                if not self.mins or value <= self.mins[0]:
                        self.mins.appendleft(value)

        def pop_front(self):
                "يسحب من الأمام."
                if not self.items:
                        raise IndexError("empty deque")
                value = self.items.popleft()
                if self.mins and self.mins[0] == value:
                        self.mins.popleft()
                return value

        def pop_back(self):
                "يسحب من النهاية."
                if not self.items:
                        raise IndexError("empty deque")
                value = self.items.pop()
                if self.mins and self.mins[-1] == value:
                        self.mins.pop()
                return value

        def get_min(self):
                "أدنى عنصر."
                if not self.mins:
                        return None
                return self.mins[0]

        def __len__(self):
                return len(self.items)


def window_minimums(values, window):
        "أدنى كل نافذة عبر MinDeque."
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        dq = MinDeque()
        out = []
        for index, value in enumerate(values):
                dq.push_back(value)
                if index >= window:
                        dq.pop_front()
                if index >= window - 1:
                        out.append(dq.get_min())
        return out


def max_sliding_abs_diff(values, window):
        "أقصى فرق مطلق في كل نافذة."
        mins = window_minimums(values, window)
        maxes = []
        dq = deque()
        for index, value in enumerate(values):
                while dq and values[dq[-1]] <= value:
                        dq.pop()
                dq.append(index)
                if dq[0] <= index - window:
                        dq.popleft()
                if index >= window - 1:
                        maxes.append(values[dq[0]])
        return [hi - lo for hi, lo in zip(maxes, mins)]


__all__ = ["MinDeque", "window_minimums", "max_sliding_abs_diff"]
