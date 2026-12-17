"""luna_majority_element — عنصر الأغلبية.

الأكثر ظهورًا بعدّ وبويyer-مور. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


def majority_element_hash(values):
        "العنصر الأكثر ظهورًا إن تجاوز النصف."
        values = list(values)
        if not values:
                return None
        counts = Counter(values)
        candidate, count = counts.most_common(1)[0]
        return candidate if count > len(values) // 2 else None


def majority_element_vote(values):
        "بويyer-مور للتصويت."
        values = list(values)
        candidate = None
        count = 0
        for value in values:
                if count == 0:
                        candidate = value
                count += 1 if value == candidate else -1
        if candidate is None:
                return None
        verify = sum(1 for value in values if value == candidate)
        return candidate if verify > len(values) // 2 else None


def top_k_frequent(values, k):
        "أكثر k عنصرًا تكرارًا."
        values = list(values)
        k = int(k)
        if k < 0:
                raise ValueError("k must be non-negative")
        counts = Counter(values)
        return [value for value, _ in counts.most_common(k)]


def is_majority(values, candidate):
        "هل عنصر معين يشكل أغلبية؟"
        values = list(values)
        count = sum(1 for v in values if v == candidate)
        return count > len(values) // 2


def majority_element_general(values, threshold=2):
        "عناصر تظهر أكثر من 1/threshold من المجموع."
        values = list(values)
        threshold = int(threshold)
        if threshold <= 0:
                raise ValueError("threshold must be positive")
        counts = Counter(values)
        limit = len(values) // threshold
        return sorted(counts[c] for c in counts if counts[c] > limit)


__all__ = [
        "majority_element_hash", "majority_element_vote", "top_k_frequent",
        "is_majority", "majority_element_general",
]
