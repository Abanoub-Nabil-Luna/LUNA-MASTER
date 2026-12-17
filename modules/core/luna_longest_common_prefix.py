"""luna_longest_common_prefix — أطول بادئة مشتركة.

مقارنة سلاسل بأساليب متعددة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def longest_common_prefix(strings):
        "أطول بادئة مشتركة لقائمة سلاسل."
        strings = [str(s) for s in strings]
        if not strings:
                return ""
        shortest = min(strings, key=len)
        for index, char in enumerate(shortest):
                for other in strings:
                        if other[index] != char:
                                return shortest[:index]
        return shortest


def longest_common_suffix(strings):
        "أطول لاحقة مشتركة."
        strings = [str(s) for s in strings]
        if not strings:
                return ""
        reversed_strings = [s[::-1] for s in strings]
        return longest_common_prefix(reversed_strings)[::-1]


def common_prefix_count(strings):
        "عدد أحرف البادئة المشتركة."
        return len(longest_common_prefix(strings))


def longest_common_substring(left, right):
        "أطول سلسلة فرعية مشتركة (برمجة ديناميكية)."
        left = str(left)
        right = str(right)
        best = ""
        rows = len(left) + 1
        cols = len(right) + 1
        previous = [0] * cols
        for i in range(1, rows):
                current = [0] * cols
                for j in range(1, cols):
                        if left[i - 1] == right[j - 1]:
                                current[j] = previous[j - 1] + 1
                                if current[j] > len(best):
                                        best = right[j - current[j]:j]
                previous = current
        return best


def prefix_shared_by(strings, prefix):
        "هل البادئة مشتركة بين الجميع؟"
        prefix = str(prefix)
        return all(str(s).startswith(prefix) for s in strings)


__all__ = [
        "longest_common_prefix", "longest_common_suffix",
        "common_prefix_count", "longest_common_substring",
        "prefix_shared_by",
]
