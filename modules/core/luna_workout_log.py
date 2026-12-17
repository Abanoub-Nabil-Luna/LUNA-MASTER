"""luna_workout_log — سجل التمارين.

تسجيل الجلسات وحساب المجاميع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def add_entry(log, activity, minutes, calories):
        "يضيف جلسة تمرين إلى السجل."
        minutes = float(minutes)
        calories = float(calories)
        if minutes < 0 or calories < 0:
                raise ValueError("negative values")
        if not str(activity):
                raise ValueError("empty activity")
        log.append({
            "activity": str(activity),
            "minutes": minutes,
            "calories": calories,
        })
        return log


def total_minutes(log):
        "مجموع الدقائق."
        return round(sum(entry["minutes"] for entry in log), 1)


def total_calories(log):
        "مجموع السعرات."
        return round(sum(entry["calories"] for entry in log), 1)


def longest_session(log):
        "الجلسة الأطول أو None."
        if not log:
                return None
        return max(log, key=lambda entry: entry["minutes"])


def by_activity(log):
        "مجموع الدقائق لكل نشاط."
        totals = {}
        for entry in log:
                name = entry["activity"]
                totals[name] = totals.get(name, 0.0) + entry["minutes"]
        return {name: round(value, 1) for name, value in totals.items()}


__all__ = ["add_entry", "total_minutes", "total_calories", "longest_session", "by_activity"]
