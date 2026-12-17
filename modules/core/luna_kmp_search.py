"""luna_kmp_search — بحث نمط بخوارزمية KMP.

دالة الفشل ومواضع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def failure_function(pattern):
        "جدول الفشل للنمط."
        pattern = str(pattern)
        if not pattern:
                raise ValueError("empty pattern")
        table = [0] * len(pattern)
        length = 0
        for index in range(1, len(pattern)):
                while length > 0 and pattern[index] != pattern[length]:
                        length = table[length - 1]
                if pattern[index] == pattern[length]:
                        length += 1
                table[index] = length
        return table


def kmp_find_all(text, pattern):
        "كل مواضع ظهور النمط."
        text = str(text)
        pattern = str(pattern)
        if not pattern:
                return []
        if len(pattern) > len(text):
                return []
        table = failure_function(pattern)
        positions = []
        matched = 0
        for index, char in enumerate(text):
                while matched > 0 and char != pattern[matched]:
                        matched = table[matched - 1]
                if char == pattern[matched]:
                        matched += 1
                if matched == len(pattern):
                        positions.append(index - len(pattern) + 1)
                        matched = table[matched - 1]
        return positions


def kmp_count(text, pattern):
        "عدد الظهور."
        return len(kmp_find_all(text, pattern))


def kmp_first(text, pattern):
        "أول ظهور أو -1."
        positions = kmp_find_all(text, pattern)
        return positions[0] if positions else -1


def periodicity(pattern):
        "أقصر دورة للنمط إن وُجدت."
        pattern = str(pattern)
        if not pattern:
                raise ValueError("empty pattern")
        table = failure_function(pattern)
        candidate = len(pattern) - table[-1]
        if candidate < len(pattern) and len(pattern) % candidate == 0:
                return pattern[:candidate]
        return None


def longest_prefix_suffix(pattern):
        "أطول لاحقة تساوي بادئة."
        table = failure_function(pattern)
        return table[-1] if table else 0


__all__ = ["failure_function", "kmp_find_all", "kmp_count", "kmp_first", "periodicity", "longest_prefix_suffix"]
