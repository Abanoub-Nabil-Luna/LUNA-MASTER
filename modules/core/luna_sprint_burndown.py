"""luna_sprint_burndown — مخطط الاحتراق.

تحليل تقدم السبرنت. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def ideal_line(total_points, days):
        "الخط المثالي للاحتراق."
        total_points = float(total_points)
        days = int(days)
        if total_points < 0 or days <= 0:
                raise ValueError("bad input")
        step = total_points / days
        return [round(total_points - step * d, 2) for d in range(days + 1)]


def actual_pace(remaining):
        "الوتيرة الفعلية."
        if not isinstance(remaining, list) or len(remaining) < 2:
                raise ValueError("remaining must be a list of 2+ values")
        return round((remaining[0] - remaining[-1]) / (len(remaining) - 1), 2)


def ahead_or_behind(remaining, ideal):
        "هل السير أمام أم خلف الخط المثالي؟"
        if not isinstance(remaining, list) or not isinstance(ideal, list):
                raise ValueError("remaining and ideal must be lists")
        if len(remaining) != len(ideal) or not remaining:
                raise ValueError("length mismatch")
        last_actual = remaining[-1]
        last_ideal = ideal[-1]
        if last_actual < last_ideal:
            return "ahead"
        if last_actual > last_ideal:
            return "behind"
        return "on_track"


def days_needed(remaining, pace):
        "أيام الإنجاز المتبقية."
        remaining = float(remaining)
        pace = float(pace)
        if remaining < 0 or pace <= 0:
                raise ValueError("bad input")
        import math
        return int(math.ceil(remaining / pace))


def completion_pct(remaining):
        "نسبة الإنجاز."
        if not isinstance(remaining, list) or len(remaining) < 2:
                raise ValueError("remaining must be a list of 2+ values")
        start = float(remaining[0])
        if start <= 0:
                raise ValueError("start must be positive")
        now = float(remaining[-1])
        return round(max(min((start - now) / start * 100.0, 100.0), 0.0), 1)


__all__ = [
    "ideal_line", "actual_pace", "ahead_or_behind",
    "days_needed", "completion_pct",
]
