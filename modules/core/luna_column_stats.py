"""luna_column_stats — إحصاءات الأعمدة.

ملخص قيم عمود رقمي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def numeric_column(values):
        "يستخرج القيم الرقمية فقط."
        return [float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]


def column_summary(values):
        "ملخص عمود: عدد، متوسط، أدنى، أقصى."
        numbers = numeric_column(values)
        if not numbers:
                raise ValueError("no numeric values")
        return {
                "count": len(numbers),
                "mean": round(sum(numbers) / len(numbers), 3),
                "min": min(numbers),
                "max": max(numbers),
        }


def column_range(values):
        "المدى (أقصى - أدنى)."
        numbers = numeric_column(values)
        if not numbers:
                raise ValueError("no numeric values")
        return max(numbers) - min(numbers)


def null_ratio(values):
        "نسبة القيم الفارغة."
        if not values:
                return 0.0
        nulls = sum(1 for v in values if v is None or v == "")
        return round(nulls * 100 / len(values), 2)


def type_counts(values):
        "عدد القيم لكل نوع أساسي."
        counts = {"number": 0, "text": 0, "other": 0}
        for value in values:
                if isinstance(value, bool) or not isinstance(value, (int, float, str)):
                        counts["other"] += 1
                elif isinstance(value, (int, float)):
                        counts["number"] += 1
                else:
                        counts["text"] += 1
        return counts


__all__ = [
        "numeric_column", "column_summary", "column_range",
        "null_ratio", "type_counts",
]
