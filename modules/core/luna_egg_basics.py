"""luna_egg_basics — أساسيات البيض.

حفظ البيض وطهيه. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

EGG_CALORIES = 78.0
EGG_PROTEIN = 6.3
FRIDGE_WEEKS = 4


def eggs_calories(count):
        "سعرات عدد بيضات."
        count = int(count)
        if count < 0:
                raise ValueError("negative count")
        return round(count * EGG_CALORIES, 1)


def eggs_protein(count):
        "بروتين عدد بيضات."
        count = int(count)
        if count < 0:
                raise ValueError("negative count")
        return round(count * EGG_PROTEIN, 1)


def freshness_check(days_old):
        "فحص الطزاجة."
        days_old = int(days_old)
        if days_old < 0:
                raise ValueError("negative days")
        weeks = days_old / 7.0
        if weeks <= FRIDGE_WEEKS:
            return "fresh"
        if weeks <= FRIDGE_WEEKS + 1:
            return "use_soon"
        return "discard"


def float_test(days_old):
        "محاكاة اختبار الطفو."
        verdict = freshness_check(days_old)
        return {"days": days_old, "verdict": verdict}


def weekly_dozens(eggs_per_day):
        "دزينة الأسبوع."
        eggs_per_day = int(eggs_per_day)
        if eggs_per_day < 0:
                raise ValueError("negative count")
        return round(eggs_per_day * 7 / 12.0, 2)


__all__ = [
    "EGG_CALORIES", "EGG_PROTEIN", "FRIDGE_WEEKS",
    "eggs_calories", "eggs_protein", "freshness_check",
    "float_test", "weekly_dozens",
]
