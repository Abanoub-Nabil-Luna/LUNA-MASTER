"""luna_tea_varieties — أنواع الشاي.

أدلة تخمير الشاي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STEEP = {
    "green": (75, 180),
    "black": (95, 240),
    "herbal": (100, 300),
    "white": (80, 120),
}

CAFFEINE_LEVEL = {
    "green": "moderate",
    "black": "high",
    "herbal": "none",
    "white": "low",
}

MAX_STEEPS = {"green": 2, "black": 1, "herbal": 0, "white": 2}


def steep_guide(tea):
        "دليل تخمير (حرارة، ثوانٍ)."
        if tea not in STEEP:
                raise KeyError("unknown tea")
        return STEEP[tea]


def temp_f(celsius):
        "تحويل الحرارة إلى فهرنهايت."
        celsius = float(celsius)
        if celsius < -273.15:
                raise ValueError("below absolute zero")
        return round(celsius * 9 / 5 + 32, 1)


def caffeine_level(tea):
        "مستوى الكافيين."
        if tea not in CAFFEINE_LEVEL:
                raise KeyError("unknown tea")
        return CAFFEINE_LEVEL[tea]


def steeps_left(used_steeps, tea):
        "التخميرات المتبقية."
        if tea not in MAX_STEEPS:
                raise KeyError("unknown tea")
        used_steeps = int(used_steeps)
        if used_steeps < 0:
                raise ValueError("negative steeps")
        return max(MAX_STEEPS[tea] - used_steeps, 0)


__all__ = [
    "STEEP", "CAFFEINE_LEVEL", "MAX_STEEPS",
    "steep_guide", "temp_f", "caffeine_level", "steeps_left",
]
