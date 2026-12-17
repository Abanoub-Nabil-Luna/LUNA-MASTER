"""luna_longest_palindromic_substr — أطول متناظر فرعي.

توسيع المركز لكشف المتناظرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _expand(text, left, right):
        "يوسّع حول مركز ويعيد الحدود."
        size = len(text)
        while left >= 0 and right < size and text[left] == text[right]:
                left -= 1
                right += 1
        return left + 1, right


def longest_palindromic_substr(text):
        "أطول سلسلة متناظرة فرعية."
        text = str(text)
        if not text:
                return ""
        best_left, best_right = 0, 1
        for index in range(len(text)):
                for left, right in (_expand(text, index, index), _expand(text, index, index + 1)):
                        if right - left > best_right - best_left:
                                best_left, best_right = left, right
        return text[best_left:best_right]


def palindromic_substrings_count(text):
        "عدد السلاسل المتناظرة الفرعية."
        text = str(text)
        total = 0
        for index in range(len(text)):
                for left, right in (_expand(text, index, index), _expand(text, index, index + 1)):
                        total += (right - left) // 2
        return total


def all_palindromic_substrings(text, limit=100):
        "كل المتناظرات الفريدة بطول ≥ 2."
        text = str(text)
        found = set()
        for index in range(len(text)):
                for left, right in (_expand(text, index, index), _expand(text, index, index + 1)):
                        while right - left >= 2:
                                piece = text[left:right]
                                if piece not in found:
                                        found.add(piece)
                                        if len(found) >= limit:
                                                return sorted(found)
                        left += 1
                        right -= 1
        return sorted(found)


def shortest_palindrome_prepend(text):
        "أقصر متناظر بإضافة بادئة."
        text = str(text)
        if not text:
                return ""
        best = 0
        combined = text + "#" + text[::-1]
        size = len(text)
        for index in range(size, len(combined)):
                window = combined[size:index + 1]
                if window == window[::-1]:
                        best = index - size
        addition = text[best + 1:][::-1] if best + 1 <= size else ""
        return addition + text


__all__ = [
        "longest_palindromic_substr", "palindromic_substrings_count",
        "all_palindromic_substrings", "shortest_palindrome_prepend",
]
