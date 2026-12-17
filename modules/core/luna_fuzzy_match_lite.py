"""luna_fuzzy_match_lite — مطابقة تقريبية.

تشابه نصوص بنسب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def similarity_ratio(a, b):
        "نسبة تشابه بسيطة (1 - مسافة التحرير/الأطول)."
        a = str(a)
        b = str(b)
        if not a and not b:
                return 1.0
        longest = max(len(a), len(b))
        distance = _levenshtein(a, b)
        return round(1 - distance / longest, 3)


def _levenshtein(a, b):
        "مسافة التحرير الكلاسيكية."
        if len(a) < len(b):
                a, b = b, a
        previous = list(range(len(b) + 1))
        for i, ca in enumerate(a, start=1):
                current = [i]
                for j, cb in enumerate(b, start=1):
                        cost = 0 if ca == cb else 1
                        current.append(min(
                                previous[j] + 1,
                                current[j - 1] + 1,
                                previous[j - 1] + cost,
                        ))
                previous = current
        return previous[-1]


def best_match(query, candidates):
        "أفضل مرشح مطابق."
        if not candidates:
                return None
        return max(candidates, key=lambda candidate: similarity_ratio(query, candidate))


def matches_above(query, candidates, threshold):
        "المرشحون فوق حد تشابه."
        if not 0 <= threshold <= 1:
                raise ValueError("threshold must be 0..1")
        return [c for c in candidates if similarity_ratio(query, c) >= threshold]


def prefix_similarity(a, b):
        "طول البادئة المشتركة."
        a = str(a)
        b = str(b)
        count = 0
        for ca, cb in zip(a, b):
                if ca != cb:
                        break
                count += 1
        return count


__all__ = [
        "similarity_ratio", "best_match", "matches_above",
        "prefix_similarity", "_levenshtein",
]
