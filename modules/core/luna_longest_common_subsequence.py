"""luna_longest_common_subsequence — أطول متتالية مشتركة.

LCS بطول ومسار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def lcs_length(left, right):
        "طول أطول متتالية فرعية مشتركة."
        left = str(left)
        right = str(right)
        rows = len(left) + 1
        cols = len(right) + 1
        previous = [0] * cols
        for i in range(1, rows):
                current = [0] * cols
                for j in range(1, cols):
                        if left[i - 1] == right[j - 1]:
                                current[j] = previous[j - 1] + 1
                        else:
                                current[j] = max(previous[j], current[j - 1])
                previous = current
        return previous[-1]


def lcs_string(left, right):
        "نص أطول متتالية مشتركة."
        left = str(left)
        right = str(right)
        rows = len(left) + 1
        cols = len(right) + 1
        table = [[0] * cols for _ in range(rows)]
        for i in range(1, rows):
                for j in range(1, cols):
                        if left[i - 1] == right[j - 1]:
                                table[i][j] = table[i - 1][j - 1] + 1
                        else:
                                table[i][j] = max(table[i - 1][j], table[i][j - 1])
        out = []
        i, j = len(left), len(right)
        while i > 0 and j > 0:
                if left[i - 1] == right[j - 1]:
                        out.append(left[i - 1])
                        i -= 1
                        j -= 1
                elif table[i - 1][j] >= table[i][j - 1]:
                        i -= 1
                else:
                        j -= 1
        return "".join(reversed(out))


def shortest_common_supersequence(left, right):
        "أقصر supersequence مشتركة."
        left = str(left)
        right = str(right)
        shared = lcs_string(left, right)
        result = []
        i = j = 0
        for ch in shared:
                while i < len(left) and left[i] != ch:
                        result.append(left[i])
                        i += 1
                while j < len(right) and right[j] != ch:
                        result.append(right[j])
                        j += 1
                result.append(ch)
                i += 1
                j += 1
        result.append(left[i:])
        result.append(right[j:])
        return "".join(result)


def lcs_of_many(strings):
        "LCS لعدة سلاسل (تنازلي بالطول)."
        strings = [str(s) for s in strings]
        if not strings:
                return ""
        current = strings[0]
        for other in strings[1:]:
                current = lcs_string(current, other)
                if not current:
                        return ""
        return current


def edit_distance_via_lcs(left, right):
        "مسافة التعديل عبر LCS (حذف/إضافة فقط)."
        shared = lcs_length(left, right)
        return len(str(left)) + len(str(right)) - 2 * shared


__all__ = [
        "lcs_length", "lcs_string", "shortest_common_supersequence",
        "lcs_of_many", "edit_distance_via_lcs",
]
