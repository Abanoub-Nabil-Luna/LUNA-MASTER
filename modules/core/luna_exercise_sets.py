"""luna_exercise_sets — مجموعات التمرين.

حجم المجموعة وحساب 1RM. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def volume(weight, reps):
        "حجم المجموعة (وزن × تكرارات)."
        weight = float(weight)
        reps = int(reps)
        if weight < 0 or reps < 0:
                raise ValueError("negative values")
        return round(weight * reps, 1)


def total_volume(sets):
        "حجم كل المجموعات [(وزن, تكرارات), ...]."
        return round(sum(volume(weight, reps) for weight, reps in sets), 1)


def best_set(sets):
        "المجموعة الأعلى حجمًا أو None."
        if not sets:
                return None
        return max(sets, key=lambda pair: volume(pair[0], pair[1]))


def one_rep_max(weight, reps):
        "تقدير 1RM بمعادلة إبلي."
        weight = float(weight)
        reps = int(reps)
        if weight <= 0 or reps <= 0:
                raise ValueError("values must be positive")
        return round(weight * (1 + reps / 30), 1)


def average_reps(sets):
        "متوسط التكرارات."
        if not sets:
                return 0.0
        return round(sum(int(reps) for _weight, reps in sets) / len(sets), 1)


__all__ = ["volume", "total_volume", "best_set", "one_rep_max", "average_reps"]
