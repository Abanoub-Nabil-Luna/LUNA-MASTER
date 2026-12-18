"""luna_hydration_log — سجل الترطيب.

تتبع شرب الماء خلال اليوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CUP_ML = 250


def log_cup(log, hour, cups=1):
        "تسجيل أكواب."
        if not isinstance(log, dict):
                raise ValueError("log must be dict")
        hour = int(hour)
        cups = int(cups)
        if not 0 <= hour <= 23 or cups <= 0:
                raise ValueError("bad hour or cups")
        log[hour] = log.get(hour, 0) + cups
        return log[hour]


def total_ml(log):
        "إجمالي المليلتر."
        if not isinstance(log, dict):
                raise ValueError("log must be dict")
        return sum(cups for cups in log.values()) * CUP_ML


def first_hour(log):
        "أول ساعة شرب."
        if not isinstance(log, dict) or not log:
                raise ValueError("log must be non-empty dict")
        return min(log.keys())


def spread_hours(log):
        "مدى ساعات الشرب."
        if not isinstance(log, dict) or not log:
                raise ValueError("log must be non-empty dict")
        return max(log.keys()) - min(log.keys())


def daily_report(log, target_ml):
        "تقرير اليوم."
        total = total_ml(log)
        if target_ml <= 0:
                raise ValueError("target must be positive")
        pct = round(min(total / target_ml * 100.0, 100.0), 1)
        return {
            "total_ml": total,
            "pct": pct,
            "met": total >= target_ml,
        }


__all__ = [
    "CUP_ML", "log_cup", "total_ml",
    "first_hour", "spread_hours", "daily_report",
]
