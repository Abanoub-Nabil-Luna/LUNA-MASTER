"""luna_food_journal — دفتر الطعام.

تسجيل الوجبات وحساب ملخصات اليوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def add_entry(journal, meal, calories, note=""):
        "إضافة قيد لدفتر الطعام."
        if not isinstance(journal, list):
                raise ValueError("journal must be a list")
        calories = float(calories)
        if calories < 0:
                raise ValueError("negative calories")
        if not meal:
                raise ValueError("meal required")
        entry = {"meal": meal, "calories": calories, "note": note}
        journal.append(entry)
        return entry


def total_calories(journal):
        "مجموع سعرات اليوم."
        if not isinstance(journal, list):
                raise ValueError("journal must be a list")
        return round(sum(float(e["calories"]) for e in journal), 1)


def by_meal(journal):
        "تجميع السعرات حسب نوع الوجبة."
        if not isinstance(journal, list):
                raise ValueError("journal must be a list")
        grouped = {}
        for e in journal:
                grouped[e["meal"]] = grouped.get(e["meal"], 0.0) + float(e["calories"])
        return {k: round(v, 1) for k, v in grouped.items()}


def biggest_meal(journal):
        "أكبر وجبة سعراتًا."
        grouped = by_meal(journal)
        if not grouped:
                return None
        return max(grouped.items(), key=lambda pair: pair[1])[0]


def over_budget(journal, budget):
        "هل تجاوز اليوم الميزانية؟"
        budget = float(budget)
        if budget < 0:
                raise ValueError("negative budget")
        return total_calories(journal) > budget


__all__ = [
    "add_entry", "total_calories", "by_meal",
    "biggest_meal", "over_budget",
]
