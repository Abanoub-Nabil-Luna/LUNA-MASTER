"""luna_quartiles — إحصاءات وصفية للربعيات.

رتبيات ومئينات مبسطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def percentile(values, pct):
        "مئين باستيفاء خطي."
        values = sorted(float(v) for v in values)
        if not values:
                raise ValueError("empty values")
        pct = min(100.0, max(0.0, float(pct)))
        if len(values) == 1:
                return values[0]
        rank = (len(values) - 1) * pct / 100.0
        low = int(rank)
        high = min(low + 1, len(values) - 1)
        fraction = rank - low
        return values[low] * (1 - fraction) + values[high] * fraction


def quartile_set(values):
        "خمسة أرقام: أدنى وQ1 وQ2 وQ3 وأقصى."
        values = list(values)
        if len(values) < 2:
                raise ValueError("need at least two values")
        return {
                "min": min(values),
                "q1": percentile(values, 25),
                "median": percentile(values, 50),
                "q3": percentile(values, 75),
                "max": max(values),
        }


def deciles(values):
        "عشرة مئينات."
        return [percentile(values, d * 10) for d in range(1, 10)]


def rank_of(values, value):
        "رتب قيمة كنسبة 0..100."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        below = sum(1 for v in values if v < value)
        equal = sum(1 for v in values if v == value)
        return round((below + 0.5 * equal) / len(values) * 100.0, 4)


def boxplot_stats(values, factor=1.5):
        "إحصاءات صندوق مع شواذ."
        summary = quartile_set(values)
        spread = summary["q3"] - summary["q1"]
        low = summary["q1"] - float(factor) * spread
        high = summary["q3"] + float(factor) * spread
        summary["whisker_low"] = min(v for v in values if v >= low)
        summary["whisker_high"] = max(v for v in values if v <= high)
        summary["outliers"] = sorted(v for v in values if v < low or v > high)
        return summary


__all__ = ["percentile", "quartile_set", "deciles", "rank_of", "boxplot_stats"]
