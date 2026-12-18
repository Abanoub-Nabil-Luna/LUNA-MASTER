"""luna_screen_time — وقت الشاشة.

تتبع وقت الشاشة وتقييمه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DAILY_LIMIT_HOURS = 6.0


def over_limit(hours):
        "هل تجاوز الحد اليومي؟"
        hours = float(hours)
        if hours < 0:
                raise ValueError("negative hours")
        return hours > DAILY_LIMIT_HOURS


def weekly_total(daily_hours):
        "مجموع الأسبوع."
        if not isinstance(daily_hours, list):
                raise ValueError("daily_hours must be a list")
        total = sum(float(h) for h in daily_hours)
        return round(total, 2)


def daily_average(daily_hours):
        "متوسط اليوم."
        if not isinstance(daily_hours, list) or not daily_hours:
                raise ValueError("daily_hours must be non-empty list")
        return round(weekly_total(daily_hours) / len(daily_hours), 2)


def cut_plan(hours):
        "خطة التقليل."
        hours = float(hours)
        if hours < 0:
                raise ValueError("negative hours")
        if hours <= DAILY_LIMIT_HOURS:
                return {"status": "ok", "cut_minutes": 0}
        excess = hours - DAILY_LIMIT_HOURS
        return {"status": "over", "cut_minutes": int(excess * 60)}


def app_share(app_minutes):
        "نسبة كل تطبيق."
        if not isinstance(app_minutes, dict):
                raise ValueError("app_minutes must be dict")
        total = sum(float(m) for m in app_minutes.values())
        if total <= 0:
                return {}
        return {app: round(m / total * 100.0, 1) for app, m in app_minutes.items()}


__all__ = [
    "DAILY_LIMIT_HOURS", "over_limit", "weekly_total",
    "daily_average", "cut_plan", "app_share",
]
