"""luna_legume_protein — بروتين البقوليات.

البقوليات كمصدر بروتين نباتي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

LEGUMES = {
    "lentils": {"protein": 9.0, "fiber": 7.9, "cook_min": 25},
    "chickpeas": {"protein": 8.9, "fiber": 7.6, "cook_min": 60},
    "black_beans": {"protein": 8.9, "fiber": 8.7, "cook_min": 60},
    "fava": {"protein": 7.6, "fiber": 5.4, "cook_min": 45},
}


def legume_info(legume):
        "معلومات البقلة."
        if legume not in LEGUMES:
                raise KeyError("unknown legume")
        return dict(LEGUMES[legume])


def protein_per_calorie(legume):
        "بروتين مقابل سعرات."
        if legume not in LEGUMES:
                raise KeyError("unknown legume")
        calories = {"lentils": 116, "chickpeas": 164, "black_beans": 132, "fava": 110}
        return round(LEGUMES[legume]["protein"] / calories[legume] * 100.0, 1)


def fastest_legume():
        "أسرع بقلة طهيًا."
        return min(LEGUMES.items(), key=lambda pair: (pair[1]["cook_min"], pair[0]))[0]


def bowl_nutrition(legume, bowls=1):
        "تغذية الكوب."
        if legume not in LEGUMES:
                raise KeyError("unknown legume")
        bowls = int(bowls)
        if bowls < 0:
                raise ValueError("negative bowls")
        info = LEGUMES[legume]
        return {
            "protein": round(info["protein"] * bowls, 1),
            "fiber": round(info["fiber"] * bowls, 1),
        }


def complete_protein_tip(legume):
        "نصيحة البروتين الكامل."
        if legume not in LEGUMES:
                raise KeyError("unknown legume")
        return "pair_with_grain"


__all__ = [
    "LEGUMES", "legume_info", "protein_per_calorie",
    "fastest_legume", "bowl_nutrition", "complete_protein_tip",
]
