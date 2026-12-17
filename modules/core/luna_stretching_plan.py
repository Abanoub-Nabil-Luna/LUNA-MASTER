"""luna_stretching_plan — خطة إطالات.

جلسات إطالة زمنية محسوبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CATALOG = {
    "hamstrings": 30,
    "quads": 30,
    "calves": 25,
    "shoulders": 25,
    "back": 40,
    "neck": 20,
    "hips": 35,
}


def session_time(muscles, rounds=2, hold_scale=1.0):
        "زمن الجلسة بالثواني (حِجز × تقريب × دورات)."
        if not muscles:
                raise ValueError("empty muscles")
        rounds = int(rounds)
        hold_scale = float(hold_scale)
        if rounds <= 0:
                raise ValueError("rounds must be positive")
        if hold_scale <= 0:
                raise ValueError("scale must be positive")
        total = 0
        for muscle in muscles:
                if muscle not in CATALOG:
                        raise KeyError("unknown muscle: " + str(muscle))
                total += CATALOG[muscle] * rounds
        return int(round(total * hold_scale))


def split_sides(muscle, hold_seconds, rounds):
        "زمن الجانبين (يمين ثم يسار)."
        if muscle not in CATALOG:
                raise KeyError("unknown muscle")
        hold_seconds = float(hold_seconds)
        rounds = int(rounds)
        if hold_seconds <= 0 or rounds <= 0:
                raise ValueError("positive values required")
        return int(round(hold_seconds * rounds * 2))


def weekly_minutes(muscles, sessions_per_week):
        "دقائق أسبوعية للخطة."
        if sessions_per_week <= 0:
                raise ValueError("sessions must be positive")
        seconds = session_time(muscles)
        return round(seconds * sessions_per_week / 60, 1)


def intensity_label(hold_seconds):
        "تصنيف الإطالة بزمن الحِجز."
        hold_seconds = float(hold_seconds)
        if hold_seconds <= 0:
                raise ValueError("hold must be positive")
        if hold_seconds < 20:
                return "dynamic"
        if hold_seconds <= 45:
                return "static"
        return "long_static"


__all__ = ["CATALOG", "session_time", "split_sides", "weekly_minutes", "intensity_label"]
