"""luna_calendar_heatmap — خريطة حرارية.

تصنيف أيام بكثافة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def heat_levels(values, levels=4):
        "يصنف القيم لمستويات كثافة."
        levels = int(levels)
        if levels <= 0:
                raise ValueError("levels must be positive")
        values = list(values)
        if not values:
                return []
        low, high = min(values), max(values)
        span = high - low
        out = []
        for value in values:
                if span == 0:
                        out.append(1)
                else:
                        out.append(1 + int((value - low) * levels / (span + 1)))
        return out


def active_days(values, threshold):
        "عدد الأيام النشطة فوق عتبة."
        threshold = int(threshold)
        if threshold < 0:
                raise ValueError("negative threshold")
        return sum(1 for value in values if value >= threshold)


def streak_heatmap(values):
        "سلاسل النشاط كخريطة نصية."
        marks = []
        for value in values:
                if value <= 0:
                        marks.append(".")
                elif value < 3:
                        marks.append("o")
                else:
                        marks.append("#")
        return "".join(marks)


def month_grid(values, days_in_month):
        "يوزع القيم على أسابيع الشهر."
        days_in_month = int(days_in_month)
        if days_in_month <= 0 or len(values) != days_in_month:
                raise ValueError("bad month size")
        weeks = []
        for start in range(0, days_in_month, 7):
                weeks.append(values[start:start + 7])
        return weeks


__all__ = ["heat_levels", "active_days", "streak_heatmap", "month_grid"]
