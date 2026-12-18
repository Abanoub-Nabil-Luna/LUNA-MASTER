"""luna_hydration_bottle — زجاجة الماء.

تتبع إعادة تعبئة الماء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BOTTLE_SIZES = {"small": 500, "medium": 750, "large": 1000}


def refills_needed(target_ml, bottle):
        "عدد التعبئات المطلوبة."
        if bottle not in BOTTLE_SIZES:
                raise KeyError("unknown bottle")
        target_ml = float(target_ml)
        if target_ml <= 0:
                raise ValueError("target must be positive")
        size = BOTTLE_SIZES[bottle]
        return int(-(-target_ml // size))


def bottles_consumed(refills, bottle):
        "اللترات المستهلكة."
        if bottle not in BOTTLE_SIZES:
                raise KeyError("unknown bottle")
        refills = int(refills)
        if refills < 0:
                raise ValueError("negative refills")
        return round(refills * BOTTLE_SIZES[bottle] / 1000, 2)


def hydration_pace(cups_done, hours_elapsed, target_cups=8):
        "هل الإيقاع جيد؟"
        cups_done = float(cups_done)
        hours_elapsed = float(hours_elapsed)
        target_cups = float(target_cups)
        if cups_done < 0 or hours_elapsed < 0 or target_cups <= 0:
                raise ValueError("invalid values")
        expected = target_cups * hours_elapsed / 16
        return "on_track" if cups_done >= expected else "behind"


def flavor_ideas():
        "أفكار تنقيع الماء."
        return ["lemon_mint", "cucumber_basil", "orange_ginger", "berry_sage"]


def bottle_log(refill_minutes):
        "الفواصل بين التعبئات بالدقائق."
        if len(refill_minutes) < 2:
                return []
        gaps = []
        for i in range(1, len(refill_minutes)):
                gap = float(refill_minutes[i]) - float(refill_minutes[i - 1])
                if gap < 0:
                        raise ValueError("times must be ascending")
                gaps.append(round(gap, 1))
        return gaps


__all__ = [
    "BOTTLE_SIZES", "refills_needed", "bottles_consumed",
    "hydration_pace", "flavor_ideas", "bottle_log",
]
