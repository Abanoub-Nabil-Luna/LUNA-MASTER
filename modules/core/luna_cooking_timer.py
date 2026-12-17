"""luna_cooking_timer — مؤقت الطبخ.

جدولة خطوات الطبخ. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def cook_doneness(minutes, target):
        "يقارن زمن الطبخ بالمطلوب."
        minutes = float(minutes)
        target = float(target)
        if minutes < 0 or target <= 0:
                raise ValueError("bad inputs")
        if minutes < target:
                return "underdone"
        if minutes > target * 1.1:
                return "overdone"
        return "done"


def multi_step_schedule(steps):
        "يحسب أوقات بداية خطوات متتالية."
        schedule = []
        cursor = 0
        for name, minutes in steps:
                minutes = int(minutes)
                if minutes <= 0:
                        raise ValueError("step must be positive")
                schedule.append((name, cursor, cursor + minutes))
                cursor += minutes
        return schedule


def parallel_steps(steps):
        "أقصى زمن لخطوات متوازية."
        if not steps:
                return 0
        return max(int(minutes) for _, minutes in steps)


def doneness_scale(internal_temp_c):
        "درجة استواء اللحم بالحرارة الداخلية."
        internal_temp_c = float(internal_temp_c)
        if internal_temp_c < 0:
                raise ValueError("negative temperature")
        if internal_temp_c < 52:
                return "rare"
        if internal_temp_c < 60:
                return "medium"
        if internal_temp_c < 71:
                return "well"
        return "overdone"


def preheat_note(oven_temp_c, current_temp_c):
        "متبقي التسخين."
        oven_temp_c = int(oven_temp_c)
        current_temp_c = int(current_temp_c)
        if oven_temp_c <= 0 or current_temp_c < 0:
                raise ValueError("bad temps")
        return max(0, oven_temp_c - current_temp_c)


__all__ = [
    "cook_doneness", "multi_step_schedule", "parallel_steps",
    "doneness_scale", "preheat_note",
]
