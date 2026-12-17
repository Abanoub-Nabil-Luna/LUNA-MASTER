"""luna_training_load — حمل التدريب.

حمل أسبوعي ونسب حِدّة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def session_load(rpe, minutes):
        "حمل الجلسة (RPE × الدقائق)."
        rpe = float(rpe)
        minutes = float(minutes)
        if not 0 <= rpe <= 10:
                raise ValueError("rpe out of range")
        if minutes < 0:
                raise ValueError("negative minutes")
        return round(rpe * minutes, 1)


def weekly_load(loads):
        "مجموع حمل الأسبوع."
        return round(sum(float(load) for load in loads), 1)


def monotony(daily_loads):
        "رتابة التدريب (المتوسط/الانحراف) — 0.0 إن لم يوجد تنوّع."
        daily_loads = [float(load) for load in daily_loads]
        if not daily_loads:
                raise ValueError("empty loads")
        n = len(daily_loads)
        mean = sum(daily_loads) / n
        variance = sum((load - mean) ** 2 for load in daily_loads) / n
        if variance == 0:
                return 0.0
        return round(mean / (variance ** 0.5), 2)


def strain(weekly, monotony_value):
        "الإجهاد = الحمل الأسبوعي × الرتابة."
        weekly = float(weekly)
        monotony_value = float(monotony_value)
        if weekly < 0 or monotony_value < 0:
                raise ValueError("negative values")
        return round(weekly * monotony_value, 1)


def acwr(current_week, last_four):
        "نسبة الحمل الحاد إلى المزمن."
        current_week = float(current_week)
        last_four = [float(load) for load in last_four]
        if len(last_four) != 4:
                raise ValueError("need 4 weeks")
        if any(load < 0 for load in last_four):
                raise ValueError("negative load")
        chronic = sum(last_four) / 4
        if chronic == 0:
                return 0.0
        return round(current_week / chronic, 2)


__all__ = ["session_load", "weekly_load", "monotony", "strain", "acwr"]
