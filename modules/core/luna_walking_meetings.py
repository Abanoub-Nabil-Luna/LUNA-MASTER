"""luna_walking_meetings — اجتماعات المشي.

تحويل الاجتماعات لمشي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WALK_SPEED_KMH = 4.5


def walk_distance(minutes, speed_kmh=WALK_SPEED_KMH):
        "مسافة اجتماع مشي."
        minutes = float(minutes)
        speed_kmh = float(speed_kmh)
        if minutes < 0 or speed_kmh <= 0:
                raise ValueError("invalid values")
        return round(speed_kmh * minutes / 60, 2)


def steps_burned(minutes, participants):
        "خطوات وسعرات المشاركين."
        minutes = float(minutes)
        participants = int(participants)
        if minutes < 0 or participants <= 0:
                raise ValueError("invalid values")
        steps = int(round(minutes * 95))
        calories = round(minutes * 4.0, 1)
        return {"steps": steps, "calories_per_person": calories, "participants": participants}


def meeting_type_suitability(agenda_items):
        "هل الاجتماع مناسب للمشي؟"
        if not agenda_items:
                return "unknown"
        solo_friendly = ("brainstorm", "checkin", "review", "ideation")
        if all(item in solo_friendly for item in agenda_items):
                return "walking_ok"
        if any(item in ("presentation", "demo", "whiteboard") for item in agenda_items):
                return "needs_screen"
        return "walking_ok"


def weekly_plan(meetings_minutes):
        "خطة أسبوعية لاجتماعات المشي."
        if not meetings_minutes:
                return {"sessions": 0, "total_minutes": 0}
        sessions = len(meetings_minutes)
        total = sum(float(minutes) for minutes in meetings_minutes)
        return {"sessions": sessions, "total_minutes": int(round(total))}


def outdoor_ok(weather_c, rain_mm):
        "هل الطقس مناسب؟"
        weather_c = float(weather_c)
        rain_mm = float(rain_mm)
        if rain_mm < 0:
                raise ValueError("negative rain")
        return -5 <= weather_c <= 35 and rain_mm < 2.0


__all__ = [
    "WALK_SPEED_KMH", "walk_distance", "steps_burned",
    "meeting_type_suitability", "weekly_plan", "outdoor_ok",
]
