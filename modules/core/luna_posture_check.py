"""luna_posture_check — فحص القوام.

مؤشرات وضعية الجلوس والوقوف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def screen_height_rule(eye_height_cm):
        "أعلى الشاشة عند مستوى العين أو أقل بقليل."
        eye_height_cm = float(eye_height_cm)
        if eye_height_cm <= 0:
                raise ValueError("height must be positive")
        return round(eye_height_cm * 0.95, 1)


def desk_height(elbow_height_cm):
        "ارتفاع المكتب المناسب."
        elbow_height_cm = float(elbow_height_cm)
        if elbow_height_cm <= 0:
                raise ValueError("height must be positive")
        return round(elbow_height_cm - 2.0, 1)


def break_interval(minutes_worked):
        "وقت الاستراحة الموصى به."
        minutes_worked = float(minutes_worked)
        if minutes_worked < 0:
                raise ValueError("negative minutes")
        if minutes_worked < 30:
                return 0
        if minutes_worked < 60:
                return 5
        return 10


def posture_score(flags):
        "درجة قوام من 100 تُنقص 15 لكل مشكلة."
        if not isinstance(flags, (list, tuple, set)):
                raise TypeError("flags must be a list")
        known = ("slouch", "chin_poke", "rounded_shoulders", "crossed_legs")
        penalty = sum(1 for flag in flags if flag in known)
        return max(0, 100 - penalty * 15)


def stretch_reminder(score):
        "هل يلزم تمرين إطالة؟"
        score = int(score)
        if not 0 <= score <= 100:
                raise ValueError("score out of range")
        return score < 85


__all__ = [
    "screen_height_rule", "desk_height", "break_interval",
    "posture_score", "stretch_reminder",
]
