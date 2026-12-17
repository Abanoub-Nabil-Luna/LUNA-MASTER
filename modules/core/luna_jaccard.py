"""luna_jaccard — تشابه جاكارد والنسب المئوية.

مجموعات وكرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _as_set(value):
    "يحول إلى مجموعة عناصر."
    if isinstance(value, (set, frozenset)):
        return set(value)
    if isinstance(value, dict):
        return set(value.keys())
    return set(value)


def jaccard_index(a, b):
    "مؤشر جاكارد 0..1."
    set_a = _as_set(a)
    set_b = _as_set(b)
    if not set_a and not set_b:
        return 1.0
    union = set_a | set_b
    return len(set_a & set_b) / len(union)


def jaccard_distance(a, b):
    "مسافة جاكارد 0..1."
    return 1.0 - jaccard_index(a, b)


def overlap_coefficient(a, b):
    "معامل التداخل."
    set_a = _as_set(a)
    set_b = _as_set(b)
    smaller = min(len(set_a), len(set_b))
    if smaller == 0:
        return 0.0
    return len(set_a & set_b) / smaller


def dice_coefficient(a, b):
    "معامل دايس."
    set_a = _as_set(a)
    set_b = _as_set(b)
    total = len(set_a) + len(set_b)
    if total == 0:
        return 1.0
    return 2 * len(set_a & set_b) / total


def containment(a, b):
    "هل a داخل b بالكامل؟"
    return _as_set(a) <= _as_set(b)


def weighted_jaccard(weights_a, weights_b):
    "جاكارد موزون بقواميس."
    keys = set(weights_a) | set(weights_b)
    if not keys:
        return 1.0
    minimum = sum(min(weights_a.get(k, 0), weights_b.get(k, 0)) for k in keys)
    maximum = sum(max(weights_a.get(k, 0), weights_b.get(k, 0)) for k in keys)
    if maximum == 0:
        return 1.0
    return minimum / maximum


def similarity_percent(a, b):
    "تشابه كنسبة مئوية."
    return round(jaccard_index(a, b) * 100, 2)


__all__ = [
    "jaccard_index", "jaccard_distance", "overlap_coefficient",
    "dice_coefficient", "containment", "weighted_jaccard",
    "similarity_percent",
]
