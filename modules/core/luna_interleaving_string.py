"""luna_interleaving_string — تشابك سلسلتين.

هل الثالثة تشابك الأولى والثانية؟ مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_interleaving(left, right, combined):
        "هل يمكن بناء combined بدمج left وright بالترتيب؟"
        left = str(left)
        right = str(right)
        combined = str(combined)
        if len(left) + len(right) != len(combined):
                return False
        rows = len(left) + 1
        cols = len(right) + 1
        table = [[False] * cols for _ in range(rows)]
        table[0][0] = True
        for i in range(1, rows):
                table[i][0] = table[i - 1][0] and left[i - 1] == combined[i - 1]
        for j in range(1, cols):
                table[0][j] = table[0][j - 1] and right[j - 1] == combined[j - 1]
        for i in range(1, rows):
                for j in range(1, cols):
                        ch = combined[i + j - 1]
                        table[i][j] = (table[i - 1][j] and left[i - 1] == ch) or \
                                      (table[i][j - 1] and right[j - 1] == ch)
        return table[rows - 1][cols - 1]


def interleaving_paths(left, right, limit=20):
        "أول تشابكات ممكنة كنصوص."
        left = str(left)
        right = str(right)
        results = []

        def walk(i, j, current):
                if len(results) >= limit:
                        return
                if i == len(left) and j == len(right):
                        results.append(current)
                        return
                if i < len(left):
                        walk(i + 1, j, current + left[i])
                if j < len(right):
                        walk(i, j + 1, current + right[j])

        walk(0, 0, "")
        return results


def count_interleavings(left, right):
        "عدد التشابكات الفريدة (قد يكون ضخمًا)."
        left = str(left)
        right = str(right)
        from math import comb
        return comb(len(left) + len(right), len(left))


def min_interleave_distance(left, right):
        "أقصر نص يحوي الاثنين تشابكًا (طوله ثابت: مجموع الطولين)."
        if not is_interleaving(left, right, str(left) + str(right)):
                return len(str(left)) + len(str(right))
        return len(str(left)) + len(str(right))


__all__ = [
        "is_interleaving", "interleaving_paths",
        "count_interleavings", "min_interleave_distance",
]
