"""luna_recovery_time — وقت الاستشفاء.

تقدير ساعات الاستشفاء بين الجلسات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def base_hours(rpe):
        "ساعات أساسية من شدة الجلسة (RPE)."
        rpe = float(rpe)
        if not 0 <= rpe <= 10:
                raise ValueError("rpe out of range")
        return round(rpe * 2.4, 1)


def sleep_adjustment(hours_needed, sleep_hours):
        "تعديل حسب نوم الليلة الماضية."
        hours_needed = float(hours_needed)
        sleep_hours = float(sleep_hours)
        if sleep_hours <= 0:
                raise ValueError("sleep must be positive")
        if sleep_hours >= 8:
                return round(hours_needed, 1)
        penalty = (8 - sleep_hours) * 0.5
        return round(hours_needed + penalty, 1)


def readiness_score(sleep_hours, soreness, energy):
        "درجة الجاهزية من 0 إلى 100."
        sleep_hours = float(sleep_hours)
        soreness = int(soreness)
        energy = int(energy)
        if sleep_hours < 0:
                raise ValueError("negative sleep")
        if not 0 <= soreness <= 10 or not 0 <= energy <= 10:
                raise ValueError("scales out of range")
        score = (min(sleep_hours, 8) / 8) * 40 + (10 - soreness) * 3 + energy * 3
        return int(round(min(score, 100.0)))


def rest_recommendation(readiness):
        "توصية حسب الجاهزية."
        readiness = int(readiness)
        if not 0 <= readiness <= 100:
                raise ValueError("readiness out of range")
        if readiness >= 80:
                return "full_training"
        if readiness >= 50:
                return "light_training"
        return "rest"


def hours_until_ready(remaining_pct, recovery_rate_per_hour=4.0):
        "ساعات حتى الوصول للجاهزية المطلوبة."
        remaining_pct = float(remaining_pct)
        recovery_rate_per_hour = float(recovery_rate_per_hour)
        if remaining_pct < 0:
                raise ValueError("negative pct")
        if recovery_rate_per_hour <= 0:
                raise ValueError("rate must be positive")
        return round(min(remaining_pct, 100.0) / recovery_rate_per_hour, 2)


__all__ = [
    "base_hours", "sleep_adjustment", "readiness_score",
    "rest_recommendation", "hours_until_ready",
]
