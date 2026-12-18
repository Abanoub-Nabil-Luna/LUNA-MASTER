"""luna_bread_guide — دليل الخبز.

أنواع الخبز وقيمتها الغذائية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BREADS = {
    "white": {"fiber": 1.0, "calories": 75},
    "whole_wheat": {"fiber": 2.2, "calories": 81},
    "rye": {"fiber": 1.9, "calories": 83},
    "sourdough": {"fiber": 1.2, "calories": 93},
}


def bread_info(bread):
        "معلومات الخبز."
        if bread not in BREADS:
                raise KeyError("unknown bread")
        return dict(BREADS[bread])


def fiber_ranking():
        "ترتيب الألياف."
        ranked = sorted(BREADS.items(), key=lambda pair: (-pair[1]["fiber"], pair[0]))
        return [bread for bread, _ in ranked]


def best_for_fiber():
        "الأعلى أليافًا."
        return fiber_ranking()[0]


def sandwich_calories(bread, slices=2):
        "سعرات شرائح الساندويتش."
        slices = int(slices)
        if slices < 0:
                raise ValueError("negative slices")
        if bread not in BREADS:
                raise KeyError("unknown bread")
        return slices * BREADS[bread]["calories"]


def fiber_intake(bread, slices):
        "ألياف الشرائح."
        if bread not in BREADS:
                raise KeyError("unknown bread")
        slices = int(slices)
        if slices < 0:
                raise ValueError("negative slices")
        return round(slices * BREADS[bread]["fiber"], 2)


__all__ = [
    "BREADS", "bread_info", "fiber_ranking",
    "best_for_fiber", "sandwich_calories", "fiber_intake",
]
