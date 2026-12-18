"""luna_batch_cooking — الطهي الدفعي.

تخطيط طبخ دفعات كبيرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def scale_recipe(recipe_grams, target_servings, base_servings=4):
        "تكبير وصفة."
        target_servings = int(target_servings)
        base_servings = int(base_servings)
        if target_servings <= 0 or base_servings <= 0:
                raise ValueError("servings must be positive")
        factor = target_servings / base_servings
        return {name: round(grams * factor, 1) for name, grams in recipe_grams.items()}


def containers(recipe_grams, container_ml):
        "عدد العلب المطلوبة."
        container_ml = float(container_ml)
        if container_ml <= 0:
                raise ValueError("container must be positive")
        total_ml = sum(float(grams) for grams in recipe_grams.values())
        return int(-(-total_ml // container_ml))


def fridge_days(batches, per_day=1):
        "كم يومًا تكفي الدفعات."
        batches = int(batches)
        per_day = float(per_day)
        if batches < 0 or per_day <= 0:
                raise ValueError("invalid values")
        return round(batches / per_day, 1)


def freeze_split(total_portions, fridge_max=4):
        "قسمة الحصص (تبريد/تجميد)."
        total_portions = int(total_portions)
        fridge_max = int(fridge_max)
        if total_portions < 0 or fridge_max <= 0:
                raise ValueError("invalid values")
        fridge = min(total_portions, fridge_max)
        return {"fridge": fridge, "freezer": total_portions - fridge}


def prep_time(recipe_minutes, batches):
        "زمن التحضير الكلي (مع توفير 10% لكل دفعة إضافية)."
        recipe_minutes = float(recipe_minutes)
        batches = int(batches)
        if recipe_minutes <= 0 or batches <= 0:
                raise ValueError("values must be positive")
        total = recipe_minutes * (1 + (batches - 1) * 0.9)
        return round(total, 1)


__all__ = [
    "scale_recipe", "containers", "fridge_days",
    "freeze_split", "prep_time",
]
