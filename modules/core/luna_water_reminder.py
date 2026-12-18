"""luna_water_reminder — تذكير شرب الماء.

جدولة أكواب الماء اليومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def cups_per_day(target_ml, cup_ml=250):
        "عدد الأكواب المطلوبة."
        target_ml = float(target_ml)
        cup_ml = float(cup_ml)
        if target_ml <= 0 or cup_ml <= 0:
                raise ValueError("values must be positive")
        return int(-(-target_ml // cup_ml))


def interval_minutes(wake_min, sleep_min, cups):
        "الفاصل بالدقائق بين الأكواب."
        wake_min = float(wake_min)
        sleep_min = float(sleep_min)
        cups = int(cups)
        if sleep_min <= wake_min:
                raise ValueError("sleep must be after wake")
        if cups <= 0:
                raise ValueError("cups must be positive")
        return round((sleep_min - wake_min) / cups, 1)


def due_count(now_min, wake_min, interval):
        "كم كوبًا استحق حتى الآن."
        now_min = float(now_min)
        wake_min = float(wake_min)
        interval = float(interval)
        if interval <= 0:
                raise ValueError("interval must be positive")
        if now_min < wake_min:
                return 0
        return int((now_min - wake_min) // interval)


def bottles_needed(target_ml, bottle_ml):
        "عدد القنينات."
        target_ml = float(target_ml)
        bottle_ml = float(bottle_ml)
        if target_ml <= 0 or bottle_ml <= 0:
                raise ValueError("values must be positive")
        return int(-(-target_ml // bottle_ml))


def hydration_score(cups_done, cups_target):
        "درجة ترطيب 0-100."
        cups_done = float(cups_done)
        cups_target = int(cups_target)
        if cups_target <= 0:
                raise ValueError("target must be positive")
        if cups_done < 0:
                raise ValueError("negative cups")
        pct = cups_done / cups_target * 100
        return int(round(min(pct, 100.0)))


__all__ = [
    "cups_per_day", "interval_minutes", "due_count",
    "bottles_needed", "hydration_score",
]
