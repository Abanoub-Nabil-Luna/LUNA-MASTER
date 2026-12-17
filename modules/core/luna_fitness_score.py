"""luna_fitness_score — درجة اللياقة.

مؤشر مركب من لياقة القلب والقوة والمرونة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def bmi(weight_kg, height_m):
        "مؤشر كتلة الجسم."
        weight_kg = float(weight_kg)
        height_m = float(height_m)
        if weight_kg <= 0 or height_m <= 0:
                raise ValueError("values must be positive")
        return round(weight_kg / (height_m ** 2), 1)


def bmi_category(bmi_value):
        "تصنيف مؤشر كتلة الجسم."
        bmi_value = float(bmi_value)
        if bmi_value <= 0:
                raise ValueError("bmi must be positive")
        if bmi_value < 18.5:
                return "underweight"
        if bmi_value < 25:
                return "normal"
        if bmi_value < 30:
                return "overweight"
        return "obese"


def cardio_score(resting_hr):
        "درجة لياقة القلب من النبض أثناء الراحة."
        resting_hr = float(resting_hr)
        if resting_hr <= 0:
                raise ValueError("heart rate must be positive")
        score = 100 - (resting_hr - 60) * 2.5
        return round(max(0.0, min(score, 100.0)), 1)


def strength_score(pushups, squats):
        "درجة القوة من تكرارات الضغط والقرفصاء."
        pushups = float(pushups)
        squats = float(squats)
        if pushups < 0 or squats < 0:
                raise ValueError("negative reps")
        upper = min(pushups / 40, 1.0) * 50
        lower = min(squats / 60, 1.0) * 50
        return round(upper + lower, 1)


def flexibility_score(sit_reach_cm):
        "درجة المرونة من اختبار الجلوس والوصول."
        sit_reach_cm = float(sit_reach_cm)
        score = 50 + sit_reach_cm * 2
        return round(max(0.0, min(score, 100.0)), 1)


def composite(cardio, strength, flexibility):
        "الدرجة المركبة (قلب 40%، قوة 40%، مرونة 20%)."
        cardio = float(cardio)
        strength = float(strength)
        flexibility = float(flexibility)
        if min(cardio, strength, flexibility) < 0 or max(cardio, strength, flexibility) > 100:
                raise ValueError("scores out of range")
        return round(cardio * 0.4 + strength * 0.4 + flexibility * 0.2, 1)


__all__ = [
    "bmi", "bmi_category", "cardio_score",
    "strength_score", "flexibility_score", "composite",
]
