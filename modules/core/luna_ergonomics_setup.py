"""luna_ergonomics_setup — إعداد بيئة العمل.

قياسات مريحية للمكتب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CHECKLIST_ITEMS = (
    "monitor_top_at_eye",
    "feet_flat",
    "elbows_90",
    "wrists_neutral",
    "lumbar_support",
)


def monitor_arm_cm(user_height_cm):
        "مسافة الشاشة (طول الذراع) بحدود 45-75 سم."
        user_height_cm = float(user_height_cm)
        if user_height_cm <= 0:
                raise ValueError("height must be positive")
        arm = user_height_cm * 0.25
        return round(max(45.0, min(arm, 75.0)), 1)


def chair_height(body_height_cm):
        "ارتفاع الكرسي (25% من طول الجسم)."
        body_height_cm = float(body_height_cm)
        if body_height_cm <= 0:
                raise ValueError("height must be positive")
        return round(body_height_cm * 0.25, 1)


def lighting_level(room_m2):
        "اللومن الموصى به (300 لكل متر مربع)."
        room_m2 = float(room_m2)
        if room_m2 <= 0:
                raise ValueError("area must be positive")
        return int(round(room_m2 * 300))


def setup_checklist(done):
        "العناصر الناقصة من قائمة الإعداد."
        if not isinstance(done, (list, tuple, set)):
                raise TypeError("done must be a list")
        return [item for item in CHECKLIST_ITEMS if item not in done]


def posture_break_times(work_minutes):
        "عدد الاستراحات الدقيقة (كل 30 دقيقة)."
        work_minutes = float(work_minutes)
        if work_minutes < 0:
                raise ValueError("negative minutes")
        return int(work_minutes // 30)


__all__ = [
    "CHECKLIST_ITEMS", "monitor_arm_cm", "chair_height",
    "lighting_level", "setup_checklist", "posture_break_times",
]
