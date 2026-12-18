"""luna_sugar_check — فحص السكر.

حدود السكر المضاف اليومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

# جرامات السكر المضاف الموصى بها يوميًا.
LIMITS = {"male": 36, "female": 25}


def daily_limit(sex):
        "حد السكر اليومي بالجرام."
        if sex not in LIMITS:
                raise KeyError("unknown sex")
        return LIMITS[sex]


def teaspoon_grams(teaspoons):
        "تحويل ملاعق صغيرة إلى جرام (ملعقة = 4 جرام)."
        teaspoons = float(teaspoons)
        if teaspoons < 0:
                raise ValueError("negative teaspoons")
        return round(teaspoons * 4, 1)


def grams_to_teaspoons(grams):
        "تحويل جرام إلى ملاعق صغيرة."
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(grams / 4, 1)


def over_limit(consumed_g, sex):
        "التجاوز اليومي (0 إن كان ضمن الحد)."
        consumed_g = float(consumed_g)
        if consumed_g < 0:
                raise ValueError("negative grams")
        return round(max(consumed_g - daily_limit(sex), 0.0), 1)


def item_share(item_g, sex):
        "نسبة عنصر من الحد اليومي (0-100)."
        item_g = float(item_g)
        if item_g < 0:
                raise ValueError("negative grams")
        limit = daily_limit(sex)
        return int(round(min(item_g / limit * 100, 100.0)))


__all__ = [
    "LIMITS", "daily_limit", "teaspoon_grams",
    "grams_to_teaspoons", "over_limit", "item_share",
]
