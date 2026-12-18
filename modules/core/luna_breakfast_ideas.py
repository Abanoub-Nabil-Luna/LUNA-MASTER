"""luna_breakfast_ideas — أفكار الفطور.

اقتراحات فطور بالسعرات والبروتين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MEAL_IDEAS = {
    "oats": 350,
    "eggs": 280,
    "yogurt": 200,
    "toast": 300,
    "smoothie": 250,
}

PROTEIN_G = {
    "oats": 5,
    "eggs": 12,
    "yogurt": 15,
    "toast": 4,
    "smoothie": 8,
}


def ideas_under(max_calories):
        "أفكار تحت سقف سعرات مرتبة تصاعديًا."
        max_calories = float(max_calories)
        if max_calories < 0:
                raise ValueError("negative calories")
        candidates = [(name, calories) for name, calories in MEAL_IDEAS.items() if calories <= max_calories]
        candidates.sort(key=lambda pair: (pair[1], pair[0]))
        return [name for name, _calories in candidates]


def total_breakfast(items):
        "مجموع سعرات الفطور."
        return sum(MEAL_IDEAS[item] for item in items)


def protein_rank(items):
        "ترتيب العناصر تنازليًا بالبروتين."
        scored = [(item, PROTEIN_G[item]) for item in items]
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return [item for item, _protein in scored]


def calories_band(total):
        "تصنيف وجبة الفطور."
        total = float(total)
        if total < 0:
                raise ValueError("negative calories")
        if total < 300:
                return "light"
        if total < 500:
                return "moderate"
        return "heavy"


def quick_picks(max_calories, max_count):
        "أول عدد محدود من الأفكار."
        max_count = int(max_count)
        if max_count <= 0:
                raise ValueError("count must be positive")
        return ideas_under(max_calories)[:max_count]


__all__ = [
    "MEAL_IDEAS", "PROTEIN_G", "ideas_under",
    "total_breakfast", "protein_rank", "calories_band", "quick_picks",
]
