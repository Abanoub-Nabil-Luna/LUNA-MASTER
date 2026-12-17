"""luna_max_histogram — أكبر مستطيل ومدرج.

مساحات المدرجات ومجموع المجاميع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def max_histogram_area(heights):
        "أكبر مساحة مستطيل تحت مدرج."
        heights = list(heights) + [0]
        stack = []
        best = 0
        for index, height in enumerate(heights):
                while stack and heights[stack[-1]] > height:
                        top = stack.pop()
                        width = index - stack[-1] - 1 if stack else index
                        best = max(best, heights[top] * width)
                stack.append(index)
        return best


def max_rectangle_matrix(matrix):
        "أكبر مستطيل قيمه 1 في مصفوفة ثنائية."
        if not matrix or not matrix[0]:
                return 0
        cols = len(matrix[0])
        heights = [0] * cols
        best = 0
        for row in matrix:
                for col in range(cols):
                        heights[col] = heights[col] + 1 if row[col] == 1 else 0
                best = max(best, max_histogram_area(heights))
        return best


def prefix_max(values):
        "أقصى قيمة تراكمية لكل بادئة."
        values = list(values)
        out = []
        current = None
        for value in values:
                current = value if current is None else max(current, value)
                out.append(current)
        return out


def suffix_max(values):
        "أقصى قيمة تراكمية لكل لاحقة."
        values = list(values)
        size = len(values)
        out = [None] * size
        current = None
        for index in range(size - 1, -1, -1):
                current = values[index] if current is None else max(current, values[index])
                out[index] = current
        return out


def max_sliding_window(values, window):
        "أقصى قيمة لكل نافذة منزلقة."
        values = list(values)
        window = int(window)
        if window <= 0 or window > len(values):
                return []
        from collections import deque
        dq = deque()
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


__all__ = [
        "max_histogram_area", "max_rectangle_matrix",
        "prefix_max", "suffix_max", "max_sliding_window",
]
