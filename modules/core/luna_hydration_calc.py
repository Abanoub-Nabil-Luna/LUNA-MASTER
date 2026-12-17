"""luna_hydration_calc — حساب الترطيب.

هدف شرب الماء وتعويض التمرين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def daily_target(weight_kg):
        "هدف يومي بالمليلتر (33 مل/كجم)."
        weight_kg = float(weight_kg)
        if weight_kg <= 0:
                raise ValueError("weight must be positive")
        return int(round(weight_kg * 33))


def exercise_addon(minutes, intensity):
        "إضافة ماء بعد التمرين حسب الشدة (خفيفة 4، متوسطة 7، عالية 10 مل/دقيقة)."
        minutes = float(minutes)
        rates = {"light": 4.0, "moderate": 7.0, "high": 10.0}
        if intensity not in rates:
                raise ValueError("unknown intensity")
        if minutes < 0:
                raise ValueError("negative minutes")
        return int(round(minutes * rates[intensity]))


def progress_log(target_ml, intake_ml):
        "نسبة الإنجاز (0-100)."
        target_ml = float(target_ml)
        intake_ml = float(intake_ml)
        if target_ml <= 0:
                raise ValueError("target must be positive")
        if intake_ml < 0:
                raise ValueError("negative intake")
        pct = intake_ml / target_ml * 100
        return int(round(min(pct, 100.0)))


def remaining(target_ml, intake_ml):
        "المتبقي للشرب (صفر إن تجاوز)."
        target_ml = float(target_ml)
        intake_ml = float(intake_ml)
        if target_ml <= 0:
                raise ValueError("target must be positive")
        if intake_ml < 0:
                raise ValueError("negative intake")
        return int(round(max(target_ml - intake_ml, 0.0)))


def cups_equivalent(ml, cup_ml=250):
        "عدد أكواب مكافئ."
        ml = float(ml)
        cup_ml = float(cup_ml)
        if cup_ml <= 0:
                raise ValueError("cup must be positive")
        if ml < 0:
                raise ValueError("negative ml")
        return round(ml / cup_ml, 2)


__all__ = ["daily_target", "exercise_addon", "progress_log", "remaining", "cups_equivalent"]
