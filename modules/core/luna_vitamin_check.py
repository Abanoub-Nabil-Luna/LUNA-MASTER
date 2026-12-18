"""luna_vitamin_check — فحص الفيتامينات.

الاحتياج اليومي للفيتامينات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

RDA_MG = {
    "vitamin_c": 90.0,
    "vitamin_d": 0.02,
    "vitamin_b12": 0.0024,
    "iron": 18.0,
    "calcium": 1000.0,
}


def rda(vitamin):
        "الاحتياج اليومي."
        if vitamin not in RDA_MG:
                raise KeyError("unknown vitamin")
        return RDA_MG[vitamin]


def pct_of_rda(vitamin, amount):
        "نسبة من الاحتياج."
        if vitamin not in RDA_MG:
                raise KeyError("unknown vitamin")
        amount = float(amount)
        if amount < 0:
                raise ValueError("negative amount")
        return round(min(amount / RDA_MG[vitamin] * 100.0, 100.0), 1)


def day_coverage(intakes):
        "تغطية اليوم."
        if not isinstance(intakes, dict) or not intakes:
                raise ValueError("intakes must be non-empty dict")
        coverage = {}
        for vitamin, amount in intakes.items():
                coverage[vitamin] = pct_of_rda(vitamin, amount)
        return coverage


def deficient(intakes):
        "الفيتامينات الناقصة."
        coverage = day_coverage(intakes)
        return sorted(v for v, pct in coverage.items() if pct < 50.0)


def best_food_for(vitamin):
        "أفضل مصدر غذائي."
        sources = {
            "vitamin_c": "citrus",
            "vitamin_d": "salmon",
            "vitamin_b12": "meat",
            "iron": "spinach",
            "calcium": "milk",
        }
        if vitamin not in sources:
                raise KeyError("unknown vitamin")
        return sources[vitamin]


__all__ = [
    "RDA_MG", "rda", "pct_of_rda",
    "day_coverage", "deficient", "best_food_for",
]
