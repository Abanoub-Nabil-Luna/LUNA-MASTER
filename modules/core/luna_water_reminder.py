"""luna_water_reminder — منبه الماء.

جدولة جرعات الماء اليومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

GLASS_ML = 250


def daily_target_ml(kg):
        "الهدف اليومي بالمليلتر."
        kg = float(kg)
        if kg <= 0:
                raise ValueError("kg must be positive")
        return round(kg * 33.0, 1)


def glasses_needed(ml):
        "عدد الأكواب."
        ml = float(ml)
        if ml < 0:
                raise ValueError("negative ml")
        import math
        return int(math.ceil(ml / GLASS_ML))


def intake_schedule(wake_hour, sleep_hour, glasses):
        "جدول شرب موزع."
        wake_hour = float(wake_hour)
        sleep_hour = float(sleep_hour)
        glasses = int(glasses)
        if glasses <= 0:
                raise ValueError("glasses must be positive")
        if not (0 <= wake_hour < 24 and 0 <= sleep_hour <= 24):
                raise ValueError("bad hours")
        span = (sleep_hour - wake_hour) % 24
        if span == 0:
                span = 24
        step = round(span / glasses, 2)
        times = []
        current = wake_hour
        for _ in range(glasses):
                times.append(round(current, 2))
                current = (current + step) % 24
        return times


def progress_pct(drunk_ml, target_ml):
        "نسبة الإنجاز."
        drunk_ml = float(drunk_ml)
        target_ml = float(target_ml)
        if target_ml <= 0 or drunk_ml < 0:
                raise ValueError("bad input")
        return round(min(drunk_ml / target_ml * 100.0, 100.0), 1)


def hydration_status(progress):
        "حالة الترطيب."
        progress = float(progress)
        if progress < 0:
                raise ValueError("negative progress")
        if progress >= 100:
                return "done"
        if progress >= 50:
                return "on_track"
        return "behind"


__all__ = [
    "GLASS_ML", "daily_target_ml", "glasses_needed",
    "intake_schedule", "progress_pct", "hydration_status",
]
