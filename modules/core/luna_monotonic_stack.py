"""luna_monotonic_stack — كومة رتيبة.

الأكبر التالي والمساحات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def next_greater(values, cyclic=False):
        "العنصر الأكبر التالي لكل موضع (-1 إن لا يوجد)."
        values = list(values)
        size = len(values)
        result = [-1] * size
        stack = []
        iterations = 2 * size if cyclic else size
        for index in range(iterations - 1, -1, -1):
                actual = index % size
                while stack and values[stack[-1]] <= values[actual]:
                        stack.pop()
                if stack:
                        result[actual] = values[stack[-1]]
                if not cyclic or index < size:
                        stack.append(actual)
        return result


def next_smaller(values):
        "العنصر الأصغر التالي."
        values = list(values)
        size = len(values)
        result = [-1] * size
        stack = []
        for index in range(size - 1, -1, -1):
                while stack and values[stack[-1]] >= values[index]:
                        stack.pop()
                if stack:
                        result[index] = values[stack[-1]]
                stack.append(index)
        return result


def previous_greater(values):
        "العنصر الأكبر السابق."
        values = list(values)
        size = len(values)
        result = [-1] * size
        stack = []
        for index in range(size):
                while stack and values[stack[-1]] <= values[index]:
                        stack.pop()
                if stack:
                        result[index] = values[stack[-1]]
                stack.append(index)
        return result


def stock_span_impl(prices):
        "مدى السعر المتتالي الأقل أو يساوي."
        prices = list(prices)
        spans = []
        stack = []
        for index, price in enumerate(prices):
                while stack and prices[stack[-1]] <= price:
                        stack.pop()
                spans.append(index - stack[-1] if stack else index + 1)
                stack.append(index)
        return spans


def largest_rectangle_histogram(heights):
        "أكبر مستطيل في مدرج."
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


def trapping_rain_water(heights):
        "ماء محتجز بين أعمدة."
        heights = list(heights)
        if len(heights) < 3:
                return 0
        left = 0
        right = len(heights) - 1
        left_max = right_max = 0
        water = 0
        while left < right:
                if heights[left] < heights[right]:
                        if heights[left] >= left_max:
                                left_max = heights[left]
                        else:
                                water += left_max - heights[left]
                        left += 1
                else:
                        if heights[right] >= right_max:
                                right_max = heights[right]
                        else:
                                water += right_max - heights[right]
                        right -= 1
        return water


__all__ = [
        "next_greater", "next_smaller", "previous_greater",
        "stock_span_impl", "largest_rectangle_histogram",
        "trapping_rain_water",
]
