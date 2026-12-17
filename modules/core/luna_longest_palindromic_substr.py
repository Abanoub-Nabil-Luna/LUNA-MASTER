"""luna_longest_palindromic_substr — أطول متناظر فرعي.

توسيع المركز لكشف المتناظرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _expand(text, left, right):
        "يوسّع حول مركز ويعيد الحدود بعد التوسع."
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


def _count_center(text, left, right):
        "عدد المتناظرات حول مركز واحد."
        count = 0
        size = len(text)
        while left >= 0 and right < size and text[left] == text[right]:
                count += 1
                left -= 1
                right += 1
        return count


def palindromic_substrings_count(text):
        "عدد السلاسل المتناظرة الفرعية."
        text = str(text)
        total = 0
        for index in range(len(text)):
                total += _count_center(text, index, index)
                total += _count_center(text, index, index + 1)
        return total


def all_palindromic_substrings(text, limit=100):
        "كل المتناظرات الفريدة بطول ≥ 2."
        text = str(text)
        found = set()
        size = len(text)
        for index in range(size):
                for left, right in ((index, index), (index, index + 1)):
                        l, r = left, right
                        while l >= 0 and r < size and text[l] == text[r]:
                                if r - l >= 1:
                                        found.add(text[l:r + 1])
                                        if len(found) >= limit:
                                                return sorted(found)
                                l -= 1
                                r += 1
        return sorted(found)


def shortest_palindrome_prepend(text):
        "أقصر متناظر بإضافة بادئة (عبر فشل KMP)."
        text = str(text)
        if not text:
                return ""
        rev = text[::-1]
        combined = text + "#" + rev
        failure = [0] * len(combined)
        for i in range(1, len(combined)):
                j = failure[i - 1]
                while j > 0 and combined[i] != combined[j]:
                        j = failure[j - 1]
                if combined[i] == combined[j]:
                        j += 1
                failure[i] = j
        overlap = failure[-1]
        return rev[:len(text) - overlap] + text


__all__ = [
        "longest_palindromic_substr", "palindromic_substrings_count",
        "all_palindromic_substrings", "shortest_palindrome_prepend",
]
