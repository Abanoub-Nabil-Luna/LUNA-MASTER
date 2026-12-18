"""luna_stretching_routine — روتين الإطالة.

إطالات ما قبل وبعد التمرين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PRE_WORKOUT = {
    "leg_swing": 30,
    "arm_circle": 30,
    "hip_open": 40,
}

POST_WORKOUT = {
    "hamstring": 45,
    "quad": 45,
    "shoulder": 30,
    "back": 40,
}


def routine_seconds(routine):
        "زمن الروتين."
        if routine not in ("pre", "post"):
                raise ValueError("unknown routine")
        table = PRE_WORKOUT if routine == "pre" else POST_WORKOUT
        return sum(table.values())


def hold_count(routine, rounds=1):
        "عدد الثواني المحسوبة بالجولات."
        rounds = int(rounds)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        return routine_seconds(routine) * rounds


def split_by_side(stretches):
        "الزمن لكل جانب."
        if not isinstance(stretches, dict):
                raise ValueError("stretches must be dict")
        total = sum(float(v) for v in stretches.values())
        return round(total * 2, 1)


def cooldown_gap(hr_now, hr_max):
        "هل الجسم جاهز للإطالة؟"
        hr_now = float(hr_now)
        hr_max = float(hr_max)
        if hr_max <= 0:
                raise ValueError("hr_max must be positive")
        if hr_now < 0:
                raise ValueError("negative hr")
        return hr_now <= hr_max * 0.6


def stretch_plan(routine, minutes_available):
        "الإطالات التي تتسع في الوقت."
        if routine not in ("pre", "post"):
                raise ValueError("unknown routine")
        table = PRE_WORKOUT if routine == "pre" else POST_WORKOUT
        minutes_available = int(minutes_available)
        if minutes_available < 0:
                raise ValueError("negative minutes")
        plan = []
        for name in sorted(table, key=lambda n: -table[n]):
                if table[name] <= minutes_available * 60:
                        plan.append(name)
        return plan


__all__ = [
    "PRE_WORKOUT", "POST_WORKOUT", "routine_seconds",
    "hold_count", "split_by_side", "cooldown_gap", "stretch_plan",
]
