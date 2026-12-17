"""luna_histogram_area — أكبر مستطيل في مدرج.

خوارزمية الكومة للمدرج التكراري. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def largest_rectangle(heights):
        "أكبر مساحة مستطيل في مدرج أعمدة."
        stack = []
        best = 0
        extended = list(heights) + [0]
        for index, height in enumerate(extended):
                while stack and extended[stack[-1]] > height:
                        top = stack.pop()
                        left = stack[-1] if stack else -1
                        width = index - left - 1
                        best = max(best, extended[top] * width)
                stack.append(index)
        return best


def maximal_square(matrix):
        "أكبر مربع من 1 في مصفوفة ثنائية."
        if not matrix or not matrix[0]:
                return 0
        rows, cols = len(matrix), len(matrix[0])
        dp = [[0] * cols for _ in range(rows)]
        best = 0
        for r in range(rows):
                for c in range(cols):
                        if matrix[r][c] == 1:
                                if r == 0 or c == 0:
                                        dp[r][c] = 1
                                else:
                                        dp[r][c] = 1 + min(dp[r - 1][c], dp[r][c - 1], dp[r - 1][c - 1])
                                best = max(best, dp[r][c])
        return best * best


def trapping_water(heights):
        "المياه المحتجزة بين أعمدة."
        if len(heights) < 3:
                return 0
        left, right = 0, len(heights) - 1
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


def histogram_levels(heights):
        "عدد مستويات المدرج."
        return max(heights) if heights else 0


__all__ = [
        "largest_rectangle", "maximal_square", "trapping_water", "histogram_levels",
]
