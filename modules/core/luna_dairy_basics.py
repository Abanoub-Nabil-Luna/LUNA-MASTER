"""luna_dairy_basics — أساسيات الألبان.

الألبان وقيمتها وحفظها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DAIRY = {
    "milk": {"calories": 60, "protein": 3.3, "fridge_days": 7},
    "yogurt": {"calories": 59, "protein": 10.0, "fridge_days": 14},
    "cheese": {"calories": 402, "protein": 25.0, "fridge_days": 21},
    "labneh": {"calories": 90, "protein": 8.0, "fridge_days": 10},
}


def dairy_info(item):
        "معلومات المنتج."
        if item not in DAIRY:
                raise KeyError("unknown dairy")
        return dict(DAIRY[item])


def protein_ranking():
        "ترتيب البروتين."
        ranked = sorted(DAIRY.items(), key=lambda pair: (-pair[1]["protein"], pair[0]))
        return [item for item, _ in ranked]


def protein_per_100_cal(item):
        "بروتين لكل 100 سعر."
        if item not in DAIRY:
                raise KeyError("unknown dairy")
        info = DAIRY[item]
        return round(info["protein"] / info["calories"] * 100.0, 1)


def best_value():
        "أفضل بروتين لكل سعر."
        return max(DAIRY.items(), key=lambda pair: pair[1]["protein"] / pair[1]["calories"])[0]


def expiry_check(item, days_open):
        "هل ما زال صالحًا؟"
        if item not in DAIRY:
                raise KeyError("unknown dairy")
        days_open = int(days_open)
        if days_open < 0:
                raise ValueError("negative days")
        return days_open <= DAIRY[item]["fridge_days"]


__all__ = [
    "DAIRY", "dairy_info", "protein_ranking",
    "protein_per_100_cal", "best_value", "expiry_check",
]
