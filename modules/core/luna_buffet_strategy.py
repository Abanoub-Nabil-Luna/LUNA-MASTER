"""luna_buffet_strategy — استراتيجية البوفيه.

خطط ذكية للبوفيه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def plate_rounds(rounds_calories, target_calories):
        "هل مجموع الجولات ضمن الهدف؟"
        target_calories = float(target_calories)
        if target_calories <= 0:
                raise ValueError("target must be positive")
        total = 0.0
        for round_calories in rounds_calories:
            round_calories = float(round_calories)
            if round_calories < 0:
                raise ValueError("negative round")
            total += round_calories
        return total <= target_calories


def first_plate_advice(dishes):
        "نصيحة الطبق الأول (ابدأ بالخضار)."
        if not dishes:
                return "empty_plate"
        veggies = ("salad", "soup", "grilled_veg", "steamed_veg")
        if any(dish in veggies for dish in dishes):
                return "good_start"
        return "start_with_veg"


def stop_signal(plates, fullness):
        "إشارة التوقف."
        plates = int(plates)
        fullness = int(fullness)
        if plates < 0 or not 0 <= fullness <= 10:
                raise ValueError("invalid values")
        return plates >= 3 or fullness >= 8


def dessert_room(total_calories, budget_calories=2000):
        "هل هناك مجال للحلوى؟"
        total_calories = float(total_calories)
        budget_calories = float(budget_calories)
        if total_calories < 0 or budget_calories <= 0:
                raise ValueError("invalid values")
        return total_calories < budget_calories * 0.85


def pace_minutes(hours_at_buffet):
        "دقائق الجلسة الكاملة (ساعتان كحد أقصى 90 دقيقة)."
        hours_at_buffet = float(hours_at_buffet)
        if hours_at_buffet < 0:
                raise ValueError("negative hours")
        if hours_at_buffet == 0:
                return 0
        return int(round(min(hours_at_buffet, 1.5) * 60))


__all__ = [
    "plate_rounds", "first_plate_advice", "stop_signal",
    "dessert_room", "pace_minutes",
]
