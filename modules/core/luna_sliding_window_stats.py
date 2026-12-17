"""luna_sliding_window_stats — إحصاءات النافذة.

مجاميع ومتوسطات النوافذ المنزلقة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import deque


def window_sums(values, window):
        "مجموع كل نافذة بخوارزمية خطية."
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        if window > len(values):
                return []
        current = sum(values[:window])
        out = [current]
        for index in range(window, len(values)):
                current += values[index] - values[index - window]
                out.append(current)
        return out


def window_averages(values, window):
        "متوسط كل نافذة."
        sums = window_sums(values, window)
        return [round(total / int(window), 2) for total in sums]


def window_max_deque(values, window):
        "أقصى كل نافذة بكومة رتيبة."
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


def variance_window(values, window):
        "تباين كل نافذة (عينة)."
        sums = window_sums(values, window)
        window = int(window)
        out = []
        for i, total in enumerate(sums):
                start = i
                mean = total / window
                sq = sum((v - mean) ** 2 for v in values[start:start + window])
                out.append(round(sq / (window - 1), 3) if window > 1 else 0.0)
        return out


def distinct_count_window(values, window):
        "عدد القيم المميزة في كل نافذة."
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        if window > len(values):
                return []
        out = []
        for start in range(len(values) - window + 1):
                out.append(len(set(values[start:start + window])))
        return out


__all__ = [
        "window_sums", "window_averages", "window_max_deque",
        "variance_window", "distinct_count_window",
]
