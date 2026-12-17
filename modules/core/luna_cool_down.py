"""luna_cool_down — تهدئة ما بعد التمرين.

مشي وإطالات واستشفاء نبض. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def walk_minutes(intensity):
        "دقائق المشي حسب شدة الجلسة."
        mapping = {"light": 3, "moderate": 5, "hard": 8}
        if intensity not in mapping:
                raise ValueError("unknown intensity")
        return mapping[intensity]


def heart_rate_recovery(highest_bpm, bpm_after_1min):
        "استشفاء النبض وتصنيفه."
        highest_bpm = int(highest_bpm)
        bpm_after_1min = int(bpm_after_1min)
        if highest_bpm <= 0 or bpm_after_1min <= 0:
                raise ValueError("rates must be positive")
        if bpm_after_1min > highest_bpm:
                raise ValueError("recovery above peak")
        drop = highest_bpm - bpm_after_1min
        if drop >= 20:
                return drop, "good"
        if drop >= 12:
                return drop, "fair"
        return drop, "poor"


def breathing_cycles(minutes, cycle_seconds=20):
        "عدد دورات التنفس العميق."
        minutes = float(minutes)
        cycle_seconds = float(cycle_seconds)
        if minutes < 0:
                raise ValueError("negative minutes")
        if cycle_seconds <= 0:
                raise ValueError("cycle must be positive")
        return round(minutes * 60 / cycle_seconds, 1)


def stretch_total(muscles_count, hold_seconds=20):
        "زمن الإطالات الثابتة بالدقائق."
        muscles_count = int(muscles_count)
        hold_seconds = float(hold_seconds)
        if muscles_count < 0:
                raise ValueError("negative count")
        if hold_seconds <= 0:
                raise ValueError("hold must be positive")
        return round(muscles_count * hold_seconds / 60, 2)


def cool_down_total(intensity, muscles_count):
        "مجموع التهدئة (مشي + إطالات)."
        walk = walk_minutes(intensity)
        stretches = stretch_total(muscles_count)
        return round(walk + stretches, 2)


__all__ = [
    "walk_minutes", "heart_rate_recovery", "breathing_cycles",
    "stretch_total", "cool_down_total",
]
