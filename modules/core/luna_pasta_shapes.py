"""luna_pasta_shapes — أشكال المكرونة.

أشكال المكرونة والصوصات المناسبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SHAPES = {
    "penne": {"sauce": "thick", "cook_min": 11},
    "spaghetti": {"sauce": "thin", "cook_min": 9},
    "fusilli": {"sauce": "creamy", "cook_min": 10},
    "farfalle": {"sauce": "light", "cook_min": 11},
}


def shape_info(shape):
        "معلومات الشكل."
        if shape not in SHAPES:
                raise KeyError("unknown shape")
        return dict(SHAPES[shape])


def sauce_match(sauce):
        "أشكال تناسب الصوص."
        if not sauce:
                raise ValueError("sauce required")
        return sorted(s for s, info in SHAPES.items() if info["sauce"] == sauce)


def fastest_cooking():
        "أسرع شكل طهيًا."
        return min(SHAPES.items(), key=lambda pair: (pair[1]["cook_min"], pair[0]))[0]


def al_dente_check(minutes, shape):
        "هل وصل al dente؟"
        if shape not in SHAPES:
                raise KeyError("unknown shape")
        minutes = int(minutes)
        if minutes < 0:
                raise ValueError("negative minutes")
        ideal = SHAPES[shape]["cook_min"]
        return ideal - 2 <= minutes <= ideal - 1


def batch_plan(shape, servings):
        "خطة دفعة."
        if shape not in SHAPES:
                raise KeyError("unknown shape")
        servings = int(servings)
        if servings <= 0:
                raise ValueError("servings must be positive")
        grams = servings * 80
        return {
            "grams": grams,
            "minutes": SHAPES[shape]["cook_min"],
            "water_l": round(grams / 100.0, 1),
        }


__all__ = [
    "SHAPES", "shape_info", "sauce_match",
    "fastest_cooking", "al_dente_check", "batch_plan",
]
