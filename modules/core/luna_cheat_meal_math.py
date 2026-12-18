"""luna_cheat_meal_math — حساب وجبة الغش.

تأثير وجبة الحرية على الأسبوع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def extra_calories(cheat_calories, normal_meal):
        "السعرات الزائدة."
        cheat_calories = float(cheat_calories)
        normal_meal = float(normal_meal)
        if cheat_calories < 0 or normal_meal < 0:
                raise ValueError("negative calories")
        return round(max(cheat_calories - normal_meal, 0.0), 1)


def weekly_impact(extra, weekly_budget):
        "أثر الزيادة على ميزانية الأسبوع."
        extra = float(extra)
        weekly_budget = float(weekly_budget)
        if extra < 0 or weekly_budget <= 0:
                raise ValueError("bad input")
        pct = round(extra / weekly_budget * 100.0, 1)
        if pct <= 5:
            impact = "negligible"
        elif pct <= 15:
            impact = "noticeable"
        else:
            impact = "significant"
        return {"pct": pct, "impact": impact}


def burn_off_minutes(extra, met=6.0, weight_kg=70.0):
        "دقائق الجري لحرق الزيادة."
        extra = float(extra)
        met = float(met)
        weight_kg = float(weight_kg)
        if extra < 0 or met <= 0 or weight_kg <= 0:
                raise ValueError("bad input")
        per_min = met * 3.5 * weight_kg / 200.0
        return round(extra / per_min, 1)


def compensation_plan(extra):
        "خطة تعويض."
        extra = float(extra)
        if extra < 0:
                raise ValueError("negative extra")
        if extra <= 200:
            return "walk_30min"
        if extra <= 500:
            return "workout_45min"
        return "active_day"


def month_projection(cheats_per_month, extra):
        "توقع شهري."
        cheats_per_month = int(cheats_per_month)
        extra = float(extra)
        if cheats_per_month < 0 or extra < 0:
                raise ValueError("bad input")
        return round(cheats_per_month * extra, 1)


__all__ = [
    "extra_calories", "weekly_impact", "burn_off_minutes",
    "compensation_plan", "month_projection",
]
