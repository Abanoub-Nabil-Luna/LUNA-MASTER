"""luna_sugar_limit — حد السكر.

مراقبة السكر المضاف اليومي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

WOMAN_LIMIT_G = 25.0
MAN_LIMIT_G = 36.0
TEASPOON_G = 4.0


def limit_for(sex):
        "الحد اليومي."
        if sex == "female":
            return WOMAN_LIMIT_G
        if sex == "male":
            return MAN_LIMIT_G
        raise ValueError("unknown sex")


def teaspoons(grams):
        "تحويل إلى ملاعق."
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(grams / TEASPOON_G, 1)


def over_limit(grams, sex):
        "هل تجاوز الحد؟"
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return grams > limit_for(sex)


def sugar_report(grams, sex):
        "تقرير السكر."
        grams = float(grams)
        limit = limit_for(sex)
        pct = round(min(grams / limit * 100.0, 100.0), 1)
        return {
            "grams": grams,
            "teaspoons": teaspoons(grams),
            "limit": limit,
            "pct": pct,
            "status": "over" if grams > limit else "ok",
        }


def hidden_sugar_items(items):
        "المخبوزات السكرية."
        if not isinstance(items, dict):
                raise ValueError("items must be dict")
        return sorted(item for item, grams in items.items() if grams >= 10)


__all__ = [
    "WOMAN_LIMIT_G", "MAN_LIMIT_G", "TEASPOON_G",
    "limit_for", "teaspoons", "over_limit", "sugar_report",
    "hidden_sugar_items",
]
