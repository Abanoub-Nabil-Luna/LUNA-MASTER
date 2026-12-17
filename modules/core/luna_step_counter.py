"""luna_step_counter — عداد الخطوات.

خطوات وأهداف الحركة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STRIDE_METERS = 0.75


class StepCounter:
        "عداد خطوات يومي."

        def __init__(self, goal_steps=10000):
                goal_steps = int(goal_steps)
                if goal_steps <= 0:
                        raise ValueError("goal must be positive")
                self.goal = goal_steps
                self.steps = 0

        def add_steps(self, count):
                "يضيف خطوات."
                count = int(count)
                if count < 0:
                        raise ValueError("negative steps")
                self.steps += count

        def progress(self):
                "نسبة التقدم نحو الهدف."
                return round(min(self.steps * 100 / self.goal, 100), 2)

        def goal_met(self):
                "هل تحقق الهدف؟"
                return self.steps >= self.goal

        def distance_meters(self):
                "المسافة المقطوعة بالأمتار."
                return round(self.steps * STRIDE_METERS, 1)


def calories_from_steps(steps, calories_per_step=0.04):
        "سعرات مقدرة من الخطوات."
        steps = int(steps)
        calories_per_step = float(calories_per_step)
        if steps < 0 or calories_per_step < 0:
                raise ValueError("negative inputs")
        return round(steps * calories_per_step, 2)


def active_minutes(steps, steps_per_minute=100):
        "دقائق النشاط المقدرة."
        steps = int(steps)
        steps_per_minute = int(steps_per_minute)
        if steps < 0 or steps_per_minute <= 0:
                raise ValueError("bad inputs")
        return round(steps / steps_per_minute, 1)


def best_day(daily_steps):
        "أفضل يوم (مؤشر) بالخطوات."
        if not daily_steps:
                return None
        return max(range(len(daily_steps)), key=lambda i: daily_steps[i])


__all__ = [
    "STRIDE_METERS", "StepCounter", "calories_from_steps",
    "active_minutes", "best_day",
]
