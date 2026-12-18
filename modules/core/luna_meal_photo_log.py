"""luna_meal_photo_log — سجل وجبات بالصور.

بيانات وجبات يومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MEAL_TYPES = ("breakfast", "lunch", "dinner", "snack")


def entry(hour, meal_type, calories):
        "تسجيل وجبة."
        hour = int(hour)
        if not 0 <= hour <= 23:
                raise ValueError("hour out of range")
        if meal_type not in MEAL_TYPES:
                raise ValueError("unknown meal type")
        calories = float(calories)
        if calories < 0:
                raise ValueError("negative calories")
        return {"hour": hour, "meal": meal_type, "calories": calories}


def day_summary(log):
        "ملخص اليوم."
        total = sum(float(entry["calories"]) for entry in log)
        return {"total": round(total, 1), "count": len(log)}


def missing_meals(log):
        "الوجبات الرئيسية الناقصة."
        logged = set(entry["meal"] for entry in log)
        return [meal for meal in ("breakfast", "lunch", "dinner") if meal not in logged]


def photo_streak(dates):
        "أطول سلسلة أيام تصوير متتالية."
        if not dates:
                return 0
        from datetime import date
        unique = sorted(set(date.fromisoformat(str(day)) for day in dates))
        best = 1
        current = 1
        for i in range(1, len(unique)):
                if (unique[i] - unique[i - 1]).days == 1:
                        current += 1
                        best = max(best, current)
                else:
                        current = 1
        return best


def late_meal_flag(hour):
        "وجبة متأخرة (بعد 21:00)."
        hour = int(hour)
        if not 0 <= hour <= 23:
                raise ValueError("hour out of range")
        return hour > 21


__all__ = [
    "MEAL_TYPES", "entry", "day_summary",
    "missing_meals", "photo_streak", "late_meal_flag",
]
