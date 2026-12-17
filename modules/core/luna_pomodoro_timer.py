"""luna_pomodoro_timer — مؤقت بومودورو.

دورات تركيز واستراحة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WORK_MINUTES = 25
SHORT_BREAK = 5
LONG_BREAK = 15
CYCLES_BEFORE_LONG = 4


def pomodoro_plan(work_minutes=WORK_MINUTES, cycles=4):
        "خطة دورات عمل واستراحة."
        work_minutes = int(work_minutes)
        cycles = int(cycles)
        if work_minutes <= 0 or cycles <= 0:
                raise ValueError("values must be positive")
        plan = []
        for index in range(cycles):
                plan.append(("work", work_minutes))
                if (index + 1) % CYCLES_BEFORE_LONG == 0:
                        plan.append(("long_break", LONG_BREAK))
                else:
                        plan.append(("short_break", SHORT_BREAK))
        return plan


def total_minutes(plan):
        "مجموع دقائق الخطة."
        return sum(duration for _, duration in plan)


def work_share(plan):
        "نسبة وقت العمل من الخطة."
        total = total_minutes(plan)
        if total <= 0:
                raise ValueError("empty plan")
        work = sum(duration for kind, duration in plan if kind == "work")
        return round(work * 100 / total, 2)


def pomodoros_completed(worked_minutes, work_minutes=WORK_MINUTES):
        "عدد البومودورو المكتملة."
        worked_minutes = int(worked_minutes)
        work_minutes = int(work_minutes)
        if work_minutes <= 0 or worked_minutes < 0:
                raise ValueError("bad inputs")
        return worked_minutes // work_minutes


__all__ = [
        "WORK_MINUTES", "SHORT_BREAK", "LONG_BREAK", "CYCLES_BEFORE_LONG",
        "pomodoro_plan", "total_minutes", "work_share", "pomodoros_completed",
]
