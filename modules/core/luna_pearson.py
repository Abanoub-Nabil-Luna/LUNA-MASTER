"""luna_pearson — ارتباط بيرسون وسبيرمان.

ترابط خطي ورتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


def pearson(x, y):
        "معامل بيرسون -1..1."
        x = [float(v) for v in x]
        y = [float(v) for v in y]
        if len(x) != len(y) or not x:
                raise ValueError("equal non-empty lengths required")
        size = len(x)
        mean_x = sum(x) / size
        mean_y = sum(y) / size
        covariance = sum((a - mean_x) * (b - mean_y) for a, b in zip(x, y))
        var_x = sum((a - mean_x) ** 2 for a in x)
        var_y = sum((b - mean_y) ** 2 for b in y)
        denom = math.sqrt(var_x * var_y)
        if denom == 0:
                raise ValueError("zero variance")
        return max(-1.0, min(1.0, covariance / denom))


def spearman(x, y):
        "ارتباط رتيب بالرتب."
        x = [float(v) for v in x]
        y = [float(v) for v in y]
        return pearson(_ranks(x), _ranks(y))


def _ranks(values):
        "رتب مع تعادل متوسط."
        order = sorted(range(len(values)), key=lambda i: values[i])
        ranks = [0.0] * len(values)
        index = 0
        while index < len(order):
                start = index
                value_index = order[index]
                while index + 1 < len(order) and values[order[index + 1]] == values[value_index]:
                        index += 1
                average = (start + index) / 2.0 + 1.0
                for position in range(start, index + 1):
                        ranks[order[position]] = average
                index += 1
        return ranks


def covariance_of(x, y):
        "تغاير عينة."
        x = [float(v) for v in x]
        y = [float(v) for v in y]
        if len(x) != len(y) or len(x) < 2:
                raise ValueError("need at least two pairs")
        size = len(x)
        mean_x = sum(x) / size
        mean_y = sum(y) / size
        return sum((a - mean_x) * (b - mean_y) for a, b in zip(x, y)) / (size - 1)


def correlation_strength(value):
        "وصف قوة الارتباط."
        value = abs(float(value))
        if value >= 0.8:
                return "قوي"
        if value >= 0.5:
                return "متوسط"
        if value >= 0.2:
                return "ضعيف"
        return "مهمل"


__all__ = ["pearson", "spearman", "covariance_of", "correlation_strength"]
