"""luna_levenshtein2 — مسافة تحرير محدودة وبدائل.

عتبة قصوى لتسريع الفحص. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def levenshtein_bounded(a, b, max_distance):
        "مسافة تحرير مع عتبة (يعيد العتبة+1 عند التجاوز)."
        a = str(a)
        b = str(b)
        max_distance = int(max_distance)
        if max_distance < 0:
                raise ValueError("max_distance must be non-negative")
        if abs(len(a) - len(b)) > max_distance:
                return max_distance + 1
        previous = list(range(len(b) + 1))
        for i, ca in enumerate(a, start=1):
                current = [i]
                row_min = i
                for j, cb in enumerate(b, start=1):
                        cost = 0 if ca == cb else 1
                        value = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
                        current.append(value)
                        row_min = min(row_min, value)
                if row_min > max_distance:
                        return max_distance + 1
                previous = current
        return previous[-1] if previous[-1] <= max_distance else max_distance + 1


def within_distance(a, b, max_distance):
        "فحص سريع للعتبة."
        return levenshtein_bounded(a, b, max_distance) <= max_distance


def suggest(candidate, options, max_distance=2):
        "أقرب خيارات ضمن عتبة."
        out = []
        for option in options:
                distance = levenshtein_bounded(candidate, option, max_distance)
                if distance <= max_distance:
                        out.append((option, distance))
        out.sort(key=lambda pair: (pair[1], pair[0]))
        return [option for option, _ in out]


def damerau_levenshtein(a, b):
        "مسافة مع تبديل الجوار (OSA)."
        a = str(a)
        b = str(b)
        rows = list(range(len(b) + 1))
        prev_previous = None
        for i, ca in enumerate(a, start=1):
                current = [i]
                for j, cb in enumerate(b, start=1):
                        cost = 0 if ca == cb else 1
                        value = min(rows[j] + 1, current[j - 1] + 1, rows[j - 1] + cost)
                        if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                                value = min(value, prev_previous[j - 2] + 1)
                        current.append(value)
                prev_previous = rows
                rows = current
        return rows[-1]


def similarity_ratio(a, b):
        "نسبة تشابه 0..1 من المسافة."
        a = str(a)
        b = str(b)
        longest = max(len(a), len(b))
        if longest == 0:
                return 1.0
        distance = damerau_levenshtein(a, b)
        return round(1.0 - distance / longest, 4)


__all__ = [
        "levenshtein_bounded", "within_distance", "suggest",
        "damerau_levenshtein", "similarity_ratio",
]
