"""luna_pasta_shapes — أشكال المكرونة.

أشكال المكرونة والصلصات المناسبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SHAPES = ("spaghetti", "penne", "fusilli", "farfalle", "rigatoni", "linguine")

COOK_MINUTES = {
    "spaghetti": 9,
    "penne": 11,
    "fusilli": 10,
    "farfalle": 11,
    "rigatoni": 12,
    "linguine": 9,
}

SAUCE_FOR = {
    "spaghetti": "thin",
    "penne": "chunky",
    "fusilli": "chunky",
    "farfalle": "creamy",
    "rigatoni": "chunky",
    "linguine": "thin",
}


def is_valid_shape(shape):
        "هل الشكل معروف؟"
        return shape in SHAPES


def cook_time(shape):
        "زمن الطهي بالدقائق."
        if shape not in COOK_MINUTES:
                raise KeyError("unknown shape")
        return COOK_MINUTES[shape]


def recommended_sauce(shape):
        "الصلصة المناسبة."
        if shape not in SAUCE_FOR:
                raise KeyError("unknown shape")
        return SAUCE_FOR[shape]


def shapes_for_sauce(sauce):
        "الأشكال المناسبة لصلصة."
        if sauce not in ("thin", "chunky", "creamy"):
                raise ValueError("unknown sauce")
        return sorted(shape for shape, suited in SAUCE_FOR.items() if suited == sauce)


def al_dente(shape):
        "زمن آل دنتي (أقل دقيقة)."
        return cook_time(shape) - 1


__all__ = [
    "SHAPES", "COOK_MINUTES", "SAUCE_FOR", "is_valid_shape",
    "cook_time", "recommended_sauce", "shapes_for_sauce", "al_dente",
]
