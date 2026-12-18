"""luna_spice_guide — دليل التوابل.

أزواج التوابل والحرارة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

HEAT_SCALE = {
    "black_pepper": 2,
    "chili_flakes": 7,
    "cayenne": 9,
    "paprika": 1,
    "cumin": 2,
    "turmeric": 0,
}


def heat_level(spice):
        "درجة حرارة توابل."
        if spice not in HEAT_SCALE:
                raise KeyError("unknown spice")
        return HEAT_SCALE[spice]


def mild_blend(spices):
        "أدنى حرارة في خلطة."
        if not spices:
                raise ValueError("empty blend")
        return min(heat_level(spice) for spice in spices)


def blend_heat(spices):
        "متوسط حرارة الخلطة."
        if not spices:
                raise ValueError("empty blend")
        return round(sum(heat_level(spice) for spice in spices) / len(spices), 1)


def blend_verdict(spices):
        "تصنيف الخلطة."
        heat = blend_heat(spices)
        if heat <= 1:
                return "mild"
        if heat <= 5:
                return "medium"
        return "hot"


def tone_down(spices):
        "أقل التوابل حرارة لخلطة حارة."
        if not spices:
                raise ValueError("empty blend")
        sorted_spices = sorted(set(spices), key=lambda spice: (heat_level(spice), spice))
        return sorted_spices[:2]


__all__ = [
    "HEAT_SCALE", "heat_level", "mild_blend",
    "blend_heat", "blend_verdict", "tone_down",
]
