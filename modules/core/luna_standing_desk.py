"""luna_standing_desk — المكتب الواقف.

جدولة الوقوف والجلوس. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CYCLE_MINUTES = 60
SIT_SHARE = 0.6


def cycle_minutes(cycle=CYCLE_MINUTES, sit_share=SIT_SHARE):
        "دقائق الجلوس والوقوف في الدورة."
        cycle = float(cycle)
        sit_share = float(sit_share)
        if cycle <= 0 or not 0 < sit_share < 1:
                raise ValueError("invalid values")
        sit = round(cycle * sit_share, 1)
        stand = round(cycle - sit, 1)
        return {"sit": sit, "stand": stand}


def standing_ratio(minutes_standing, minutes_sitting):
        "نسبة الوقوف."
        minutes_standing = float(minutes_standing)
        minutes_sitting = float(minutes_sitting)
        if minutes_standing < 0 or minutes_sitting < 0:
                raise ValueError("negative minutes")
        total = minutes_standing + minutes_sitting
        if total == 0:
                return 0.0
        return round(minutes_standing / total, 2)


def daily_goal_minutes(work_minutes, target_share=0.3):
        "دقائق الوقوف اليومية المستهدفة."
        work_minutes = float(work_minutes)
        target_share = float(target_share)
        if work_minutes < 0 or not 0 <= target_share <= 1:
                raise ValueError("invalid values")
        return int(round(work_minutes * target_share))


def transition_count(cycles):
        "عدد مرات التبديل في اليوم."
        cycles = int(cycles)
        if cycles < 0:
                raise ValueError("negative cycles")
        return cycles * 2


def calories_standing(minutes_standing, weight_kg):
        "سعرات الوقوف التقديرية."
        minutes_standing = float(minutes_standing)
        weight_kg = float(weight_kg)
        if minutes_standing < 0 or weight_kg <= 0:
                raise ValueError("invalid values")
        return round(minutes_standing * 0.04 * weight_kg, 1)


__all__ = [
    "CYCLE_MINUTES", "SIT_SHARE", "cycle_minutes",
    "standing_ratio", "daily_goal_minutes", "transition_count", "calories_standing",
]
