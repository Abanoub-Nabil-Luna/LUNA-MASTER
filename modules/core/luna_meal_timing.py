"""luna_meal_timing — توقيت الوجبات.

جدولة الوجبات وفواصلها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MEAL_WINDOWS = {
    "breakfast": (6, 10),
    "lunch": (12, 15),
    "dinner": (18, 21),
}


def meal_for_hour(hour):
        "الوجبة المناسبة لساعة (0-23)."
        hour = int(hour)
        if not 0 <= hour <= 23:
                raise ValueError("hour out of range")
        for meal, (start, end) in MEAL_WINDOWS.items():
                if start <= hour < end:
                        return meal
        return "snack"


def gap_ok(previous_minutes, now_minutes, min_gap=180):
        "هل مضى فاصل كافٍ بين الوجبات؟"
        previous_minutes = float(previous_minutes)
        now_minutes = float(now_minutes)
        min_gap = float(min_gap)
        if now_minutes < previous_minutes:
                raise ValueError("now before previous")
        return (now_minutes - previous_minutes) >= min_gap


def meal_spacing(meal_minutes):
        "متوسط الفاصل بين الوجبات."
        meal_minutes = sorted(float(minutes) for minutes in meal_minutes)
        if len(meal_minutes) < 2:
                raise ValueError("need at least 2 meals")
        gaps = [meal_minutes[i] - meal_minutes[i - 1] for i in range(1, len(meal_minutes))]
        return round(sum(gaps) / len(gaps), 1)


def late_night_flag(eating_minutes):
        "هل الأكل متأخر (بعد 22:00)؟"
        eating_minutes = float(eating_minutes)
        if eating_minutes < 0:
                raise ValueError("negative minutes")
        clock = eating_minutes % 1440
        return clock >= 22 * 60


def meals_per_day(calories, meal_cal=500):
        "عدد الوجبات الموصى به."
        calories = float(calories)
        meal_cal = float(meal_cal)
        if calories <= 0 or meal_cal <= 0:
                raise ValueError("values must be positive")
        return max(3, int(round(calories / meal_cal)))


__all__ = [
    "MEAL_WINDOWS", "meal_for_hour", "gap_ok",
    "meal_spacing", "late_night_flag", "meals_per_day",
]
