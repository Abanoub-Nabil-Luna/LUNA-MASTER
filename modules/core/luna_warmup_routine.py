"""luna_warmup_routine — روتين الإحماء.

مراحل إحماء وزمنها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PHASES = ("pulse_raiser", "mobility", "movement_prep")


def phase_minutes(phase, body_weight_kg):
        "دقائق كل مرحلة حسب وزن الجسم."
        if phase not in PHASES:
                raise KeyError("unknown phase")
        body_weight_kg = float(body_weight_kg)
        if body_weight_kg <= 0:
                raise ValueError("weight must be positive")
        base = {"pulse_raiser": 0.05, "mobility": 0.06, "movement_prep": 0.04}
        return max(3, int(round(body_weight_kg * base[phase])))


def total_minutes(body_weight_kg):
        "مجموع الإحماء بالدقائق."
        return sum(phase_minutes(phase, body_weight_kg) for phase in PHASES)


def sequence():
        "ترتيب المراحل."
        return list(PHASES)


def scale_for_intensity(minutes, intensity):
        "تعديل زمن الإحماء حسب شدة التمرين القادم."
        minutes = float(minutes)
        factors = {"light": 0.7, "moderate": 1.0, "hard": 1.3}
        if intensity not in factors:
                raise ValueError("unknown intensity")
        if minutes < 0:
                raise ValueError("negative minutes")
        return round(minutes * factors[intensity], 1)


__all__ = ["PHASES", "phase_minutes", "total_minutes", "sequence", "scale_for_intensity"]
