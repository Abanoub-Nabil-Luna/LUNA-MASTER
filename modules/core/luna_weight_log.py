"""luna_weight_log — سجل الوزن.

تتبع الوزن والاتجاهات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def add_entry(log, day, kg):
        "إضافة قياس."
        if not isinstance(log, dict):
                raise ValueError("log must be dict")
        day = int(day)
        kg = float(kg)
        if day < 1 or kg <= 0:
                raise ValueError("bad entry")
        log[day] = kg
        return kg


def change(log):
        "التغير الكلي."
        if not isinstance(log, dict) or len(log) < 2:
                raise ValueError("need at least two entries")
        days = sorted(log.keys())
        return round(log[days[-1]] - log[days[0]], 1)


def trend(log):
        "اتجاه الوزن."
        delta = change(log)
        if delta > 0:
            return "up"
        if delta < 0:
            return "down"
        return "flat"


def average(log):
        "متوسط الوزن."
        if not isinstance(log, dict) or not log:
                raise ValueError("log must be non-empty dict")
        return round(sum(log.values()) / len(log), 1)


def weekly_rate(log):
        "معدل التغير الأسبوعي."
        if not isinstance(log, dict) or len(log) < 2:
                raise ValueError("need at least two entries")
        days = sorted(log.keys())
        span = days[-1] - days[0]
        if span <= 0:
                raise ValueError("span must be positive")
        weeks = span / 7.0
        return round(change(log) / weeks, 2)


__all__ = [
    "add_entry", "change", "trend",
    "average", "weekly_rate",
]
