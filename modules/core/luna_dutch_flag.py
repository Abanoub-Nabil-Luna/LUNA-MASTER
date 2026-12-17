"""luna_dutch_flag — تقسيم علم هولندا الثلاثي.

ثلاثة مناطق بمؤشرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def dutch_flag_partition(values, pivot):
        "يقسم إلى أصغر/يساوي/أكبر بمؤشرات ثلاثة."
        values = list(values)
        low = 0
        mid = 0
        high = len(values) - 1
        while mid <= high:
                if values[mid] < pivot:
                        values[low], values[mid] = values[mid], values[low]
                        low += 1
                        mid += 1
                elif values[mid] == pivot:
                        mid += 1
                else:
                        values[mid], values[high] = values[high], values[mid]
                        high -= 1
        return values, {"low": low, "mid": mid, "high": high + 1}


def sort_three_colors(values):
        "يرتب قيمًا من {0,1,2} بمنطقة واحدة."
        values = list(values)
        if any(v not in (0, 1, 2) for v in values):
                raise ValueError("values must be 0, 1 or 2")
        result, _ = dutch_flag_partition(values, 1)
        return result


def three_way_split(values, low_key, high_key):
        "يقسم إلى ثلاث قوائم."
        less = []
        between = []
        greater = []
        for value in values:
                if value < low_key:
                        less.append(value)
                elif value > high_key:
                        greater.append(value)
                else:
                        between.append(value)
        return less, between, greater


def partition_around(values, pivot):
        "قسمان فقط حول محور."
        less = [v for v in values if v < pivot]
        greater_equal = [v for v in values if v >= pivot]
        return less, greater_equal


def zone_report(values, pivot):
        "تقرير أحجام المناطق."
        smaller = sum(1 for v in values if v < pivot)
        equal = sum(1 for v in values if v == pivot)
        greater = sum(1 for v in values if v > pivot)
        return {"smaller": smaller, "equal": equal, "greater": greater}


__all__ = ["dutch_flag_partition", "sort_three_colors", "three_way_split", "partition_around", "zone_report"]
