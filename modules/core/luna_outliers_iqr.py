"""luna_outliers_iqr — كشف الشواذ بالربيعيات.

حدود توكي وحسابات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def quartiles_of(values):
        "الربيعيات Q1 وQ2 وQ3."
        values = sorted(float(v) for v in values)
        if len(values) < 4:
                raise ValueError("need at least four values")

        def percentile(sorted_values, pct):
                rank = (len(sorted_values) - 1) * pct / 100.0
                low = int(rank)
                high = min(low + 1, len(sorted_values) - 1)
                fraction = rank - low
                return sorted_values[low] * (1 - fraction) + sorted_values[high] * fraction

        return percentile(values, 25), percentile(values, 50), percentile(values, 75)


def iqr(values):
        "المدى الربيعي."
        q1, _q2, q3 = quartiles_of(values)
        return q3 - q1


def tukey_bounds(values, factor=1.5):
        "حدود توكي السفلية والعلوية."
        q1, _q2, q3 = quartiles_of(values)
        spread = q3 - q1
        return q1 - float(factor) * spread, q3 + float(factor) * spread


def outliers_iqr(values, factor=1.5):
        "قيم شاذة خارج حدود توكي."
        low, high = tukey_bounds(values, factor)
        return [v for v in values if v < low or v > high]


def is_outlier(value, values, factor=1.5):
        "فحص قيمة واحدة."
        low, high = tukey_bounds(values, factor)
        return value < low or value > high


def outlier_ratio(values, factor=1.5):
        "نسبة الشواذ."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        return round(len(outliers_iqr(values, factor)) / len(values), 4)


def winsorize(values, factor=1.5):
        "يقص الشواذ إلى الحدود."
        low, high = tukey_bounds(values, factor)
        return [min(max(v, low), high) for v in values]


__all__ = [
        "quartiles_of", "iqr", "tukey_bounds", "outliers_iqr",
        "is_outlier", "outlier_ratio", "winsorize",
]
