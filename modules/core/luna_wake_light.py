"""luna_wake_light — ضوء الاستيقاظ.

محاكاة الفجر والمصباح. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def light_steps(total_minutes):
        "مراحل تدرج الضوء."
        total_minutes = float(total_minutes)
        if total_minutes <= 0:
                raise ValueError("minutes must be positive")
        half = round(total_minutes / 2, 1)
        return [
            (0, 10),
            (half, 40),
            (total_minutes, 100),
        ]


def brightness_at(elapsed_minutes, total_minutes):
        "السطوع عند لحظة معينة (10→100 خطيًا)."
        elapsed_minutes = float(elapsed_minutes)
        total_minutes = float(total_minutes)
        if elapsed_minutes < 0 or total_minutes <= 0:
                raise ValueError("invalid values")
        if elapsed_minutes >= total_minutes:
                return 100.0
        return round(10 + 90 * elapsed_minutes / total_minutes, 1)


def alarm_vs_light(wake_minutes, sunrise_minutes):
        "مقدمة الضوء على المنبه (موجب = ضوء قبل المنبه)."
        wake_minutes = float(wake_minutes)
        sunrise_minutes = float(sunrise_minutes)
        if min(wake_minutes, sunrise_minutes) < 0:
                raise ValueError("negative minutes")
        return int(round(wake_minutes - sunrise_minutes))


def lux_advice(distance_cm):
        "نصيحة مسافة المصباح."
        distance_cm = float(distance_cm)
        if distance_cm < 0:
                raise ValueError("negative distance")
        if distance_cm <= 30:
                return "close"
        if distance_cm <= 60:
                return "medium"
        return "far"


def season_sunrise(month):
        "شروق تقريبي بالدقائق من منتصف الليل."
        month = int(month)
        if not 1 <= month <= 12:
                raise ValueError("month out of range")
        if month in (6, 7):
                return 300
        if month in (12, 1, 2):
                return 420
        return 360


__all__ = [
    "light_steps", "brightness_at", "alarm_vs_light",
    "lux_advice", "season_sunrise",
]
