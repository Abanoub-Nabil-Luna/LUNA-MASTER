"""luna_pushup_counter — عدّاد الضغط.

جلسات ضغط ومستويات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def level(max_reps):
        "مستوى حسب أقصى عدد تكرارات."
        max_reps = int(max_reps)
        if max_reps < 0:
                raise ValueError("negative reps")
        if max_reps < 10:
                return "beginner"
        if max_reps < 25:
                return "intermediate"
        if max_reps < 40:
                return "advanced"
        return "elite"


def ladder_plan(max_reps, rungs=5):
        "سُلّم تنازلي: 80% من الأقصى ينقص تدريجيًا."
        max_reps = int(max_reps)
        rungs = int(rungs)
        if max_reps <= 0 or rungs <= 0:
                raise ValueError("values must be positive")
        start = max(1, int(round(max_reps * 0.8)))
        step = max(1, start // rungs)
        plan = []
        current = start
        for _i in range(rungs):
                plan.append(max(1, current))
                current -= step
        return plan


def weekly_volume(plan, sessions=3):
        "الحجم الأسبوعي."
        sessions = int(sessions)
        if sessions <= 0:
                raise ValueError("sessions must be positive")
        return sum(plan) * sessions


def improvement_pct(old_reps, new_reps):
        "نسبة التحسن."
        old_reps = float(old_reps)
        new_reps = float(new_reps)
        if old_reps <= 0:
                raise ValueError("old must be positive")
        if new_reps < 0:
                raise ValueError("negative new")
        return round((new_reps - old_reps) / old_reps * 100, 1)


__all__ = ["level", "ladder_plan", "weekly_volume", "improvement_pct"]
