"""luna_honey_types — أنواع العسل.

خواص أنواع العسل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

HONEY_TYPES = {
    "clover": {"sweetness": 7, "color": "light"},
    "acacia": {"sweetness": 8, "color": "light"},
    "sidr": {"sweetness": 9, "color": "dark"},
    "manuka": {"sweetness": 8, "color": "dark"},
}


def honey_info(kind):
        "معلومات العسل."
        if kind not in HONEY_TYPES:
                raise KeyError("unknown honey")
        return dict(HONEY_TYPES[kind])


def sweetness_ranking():
        "ترتيب الحلاوة."
        ranked = sorted(HONEY_TYPES.items(), key=lambda pair: (-pair[1]["sweetness"], pair[0]))
        return [kind for kind, _ in ranked]


def dark_honeys():
        "العسل الداكن."
        return sorted(kind for kind, info in HONEY_TYPES.items() if info["color"] == "dark")


def tsp_calories(teaspoons):
        "سعرات ملاعق العسل."
        teaspoons = int(teaspoons)
        if teaspoons < 0:
                raise ValueError("negative teaspoons")
        return round(teaspoons * 21.0, 1)


def swap_from_sugar(sugar_tsp):
        "استبدال السكر بعسل."
        sugar_tsp = float(sugar_tsp)
        if sugar_tsp < 0:
                raise ValueError("negative teaspoons")
        return round(sugar_tsp / 1.1, 2)


__all__ = [
    "HONEY_TYPES", "honey_info", "sweetness_ranking",
    "dark_honeys", "tsp_calories", "swap_from_sugar",
]
