"""luna_food_diary — يوميات الطعام.

تسجيل تفصيلي لما تأكله. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def add_meal(diary, slot, food, calories):
        "إضافة وجبة."
        if not isinstance(diary, dict):
                raise ValueError("diary must be dict")
        if slot not in ("breakfast", "lunch", "dinner", "snack"):
                raise ValueError("unknown slot")
        calories = float(calories)
        if calories < 0:
                raise ValueError("negative calories")
        if not food:
                raise ValueError("food required")
        diary.setdefault(slot, []).append({"food": food, "calories": calories})
        return diary[slot]


def slot_calories(diary, slot):
        "سعرات وجبة معينة."
        if slot not in diary:
                return 0.0
        return round(sum(float(item["calories"]) for item in diary[slot]), 1)


def day_total(diary):
        "مجموع اليوم."
        if not isinstance(diary, dict):
                raise ValueError("diary must be dict")
        total = 0.0
        for items in diary.values():
                total += sum(float(item["calories"]) for item in items)
        return round(total, 1)


def heaviest_slot(diary):
        "الوجبة الأثقل."
        if not isinstance(diary, dict) or not diary:
                raise ValueError("diary must be non-empty dict")
        totals = {slot: slot_calories(diary, slot) for slot in diary}
        return max(totals.items(), key=lambda pair: pair[1])[0]


def calorie_report(diary):
        "تقرير اليوم."
        if not isinstance(diary, dict):
                raise ValueError("diary must be dict")
        slots = ["breakfast", "lunch", "dinner", "snack"]
        report = {slot: slot_calories(diary, slot) for slot in slots}
        report["total"] = round(sum(report.values()), 1)
        return report


__all__ = [
    "add_meal", "slot_calories", "day_total",
    "heaviest_slot", "calorie_report",
]
