"""luna_desk_stretch — إطالات المكتب.

روتين إطالة سريع أثناء العمل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STRETCHES = {
    "neck_tilt": 20,
    "shoulder_roll": 30,
    "wrist_flex": 15,
    "seated_twist": 25,
    "standing_back": 30,
    "eye_20_20": 20,
}

CATEGORY_OF = {
    "neck_tilt": "neck",
    "shoulder_roll": "shoulders",
    "wrist_flex": "wrists",
    "seated_twist": "back",
    "standing_back": "back",
    "eye_20_20": "eyes",
}


def routine_minutes(stretches, reps=2):
        "دقائق الروتين."
        if not stretches:
                raise ValueError("empty routine")
        reps = int(reps)
        if reps <= 0:
                raise ValueError("reps must be positive")
        total = 0
        for stretch in stretches:
                if stretch not in STRETCHES:
                        raise KeyError("unknown stretch: " + str(stretch))
                total += STRETCHES[stretch] * reps
        return round(total / 60, 1)


def every_x_minutes(minutes_worked, interval=60):
        "عدد التذكيرات."
        minutes_worked = float(minutes_worked)
        interval = float(interval)
        if minutes_worked < 0:
                raise ValueError("negative minutes")
        if interval <= 0:
                raise ValueError("interval must be positive")
        return int(minutes_worked // interval)


def eye_rule20(hours_screen):
        "تذكيرات 20-20-20 (3 كل ساعة)."
        hours_screen = float(hours_screen)
        if hours_screen < 0:
                raise ValueError("negative hours")
        return int(hours_screen * 3)


def stretch_balance(done):
        "الفئات الناقصة."
        if not isinstance(done, (list, tuple, set)):
                raise TypeError("done must be a list")
        for stretch in done:
                if stretch not in CATEGORY_OF:
                        raise KeyError("unknown stretch: " + str(stretch))
        covered = set(CATEGORY_OF[stretch] for stretch in done)
        wanted = ("neck", "shoulders", "wrists", "back", "eyes")
        return [category for category in wanted if category not in covered]


def next_break(last_break_min, now_min, interval=60):
        "دقائق حتى الاستراحة القادمة."
        last_break_min = float(last_break_min)
        now_min = float(now_min)
        interval = float(interval)
        if interval <= 0:
                raise ValueError("interval must be positive")
        if now_min < last_break_min:
                raise ValueError("now before last break")
        return int((now_min - last_break_min) % interval)


__all__ = [
    "STRETCHES", "CATEGORY_OF", "routine_minutes", "every_x_minutes",
    "eye_rule20", "stretch_balance", "next_break",
]
