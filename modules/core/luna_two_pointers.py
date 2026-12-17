"""luna_two_pointers — تقنيات المؤشرين.

أزواج وأهداف ودمج. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def two_sum_sorted(values, target):
        "زوج مجموعه هدف في قائمة مرتبة."
        values = list(values)
        left = 0
        right = len(values) - 1
        while left < right:
                total = values[left] + values[right]
                if total == target:
                        return (left, right)
                if total < target:
                        left += 1
                else:
                        right -= 1
        return None


def count_pairs_with_sum(values, target):
        "عدد الأزواج بمجموع هدف (قائمة مرتبة)."
        values = list(values)
        left = 0
        right = len(values) - 1
        count = 0
        while left < right:
                total = values[left] + values[right]
                if total == target:
                        if values[left] == values[right]:
                                pairs = right - left + 1
                                count += pairs * (pairs - 1) // 2
                                break
                        count_left = 1
                        while left + 1 < right and values[left + 1] == values[left]:
                                left += 1
                                count_left += 1
                        count_right = 1
                        while right - 1 > left and values[right - 1] == values[right]:
                                right -= 1
                                count_right += 1
                        count += count_left * count_right
                        left += 1
                        right -= 1
                elif total < target:
                        left += 1
                else:
                        right -= 1
        return count


def remove_duplicates_sorted(values):
        "يزيل التكرار من قائمة مرتبة بمؤشرين."
        values = list(values)
        if not values:
                return []
        write = 1
        for read in range(1, len(values)):
                if values[read] != values[write - 1]:
                        values[write] = values[read]
                        write += 1
        return values[:write]


def merge_sorted_inplace(a, b):
        "يدمج قائمتين مرتبتين من النهاية إلى قائمة أطول مساحة كافية."
        a = list(a) + [None] * len(b)
        i = len(a) - len(b) - 1
        j = len(b) - 1
        k = len(a) - 1
        while j >= 0:
                if i >= 0 and a[i] > b[j]:
                        a[k] = a[i]
                        i -= 1
                else:
                        a[k] = b[j]
                        j -= 1
                k -= 1
        return a


def is_palindrome_two_pointer(text):
        "فحص متناظر بمؤشرين."
        left = 0
        right = len(text) - 1
        while left < right:
                if text[left] != text[right]:
                        return False
                left += 1
                right -= 1
        return True


def container_with_most_water(heights):
        "أكبر مساحة ماء بين خطين."
        heights = list(heights)
        left = 0
        right = len(heights) - 1
        best = 0
        while left < right:
                width = right - left
                best = max(best, width * min(heights[left], heights[right]))
                if heights[left] < heights[right]:
                        left += 1
                else:
                        right -= 1
        return best


__all__ = [
        "two_sum_sorted", "count_pairs_with_sum", "remove_duplicates_sorted",
        "merge_sorted_inplace", "is_palindrome_two_pointer",
        "container_with_most_water",
]
