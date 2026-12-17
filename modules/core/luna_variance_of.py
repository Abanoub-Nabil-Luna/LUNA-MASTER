"""luna_variance_of — تباين وانحراف ومعامل تذبذب.

إحصاءات تشتت أساسية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


def mean_of(values):
        "المتوسط الحسابي."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        return sum(values) / len(values)


def variance_of(values, sample=False):
        "التباين (عينة أو مجتمع)."
        values = list(values)
        size = len(values)
        if size < (2 if sample else 1):
                raise ValueError("not enough values")
        mean = mean_of(values)
        denominator = size - 1 if sample else size
        return sum((v - mean) ** 2 for v in values) / denominator


def std_of(values, sample=False):
        "الانحراف المعياري."
        return math.sqrt(variance_of(values, sample))


def coefficient_of_variation(values, sample=False):
        "معامل الاختلاف النسبي."
        mean = mean_of(values)
        if mean == 0:
                raise ValueError("zero mean")
        return std_of(values, sample) / abs(mean)


def mean_absolute_deviation(values):
        "متوسط الانحراف المطلق."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        mean = mean_of(values)
        return sum(abs(v - mean) for v in values) / len(values)


def median_absolute_deviation(values):
        "انحراف مطلق وسيطي (MAD)."
        values = sorted(float(v) for v in values)
        if not values:
                raise ValueError("empty values")
        size = len(values)
        if size % 2 == 1:
                median = values[size // 2]
        else:
                median = (values[size // 2 - 1] + values[size // 2]) / 2
        deviations = sorted(abs(v - median) for v in values)
        if size % 2 == 1:
                return deviations[size // 2]
        return (deviations[size // 2 - 1] + deviations[size // 2]) / 2


def range_of(values):
        "المدى."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        return max(values) - min(values)


def z_score_of(value, values, sample=False):
        "درجة z لقيمة ضمن عينة."
        deviation = std_of(values, sample)
        if deviation == 0:
                raise ValueError("zero deviation")
        return (float(value) - mean_of(values)) / deviation


__all__ = [
        "mean_of", "variance_of", "std_of", "coefficient_of_variation",
        "mean_absolute_deviation", "median_absolute_deviation",
        "range_of", "z_score_of",
]
