"""luna_salad_jar — برطمان السلطة.

ترتيب طبقات برطمان السلطة ومدة حفظها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

LAYER_ORDER = ["dressing", "hard_veg", "protein", "grains", "leafy"]

KEEP_DAYS = {
    "with_dressing": 4,
    "dressing_separate": 5,
}


def layers():
        "طبقات البرطمان بالترتيب."
        return list(LAYER_ORDER)


def validate_layers(chosen):
        "التحقق من ترتيب الطبقات."
        if not isinstance(chosen, list):
                raise ValueError("chosen must be a list")
        if not chosen:
                return True
        indexes = []
        for layer in chosen:
                if layer not in LAYER_ORDER:
                        raise KeyError("unknown layer: " + str(layer))
                indexes.append(LAYER_ORDER.index(layer))
        return indexes == sorted(indexes)


def keep_days(has_dressing_mixed):
        "أيام الحفظ."
        key = "with_dressing" if has_dressing_mixed else "dressing_separate"
        return KEEP_DAYS[key]


def jar_calories(parts):
        "سعرات مكونات البرطمان."
        if not isinstance(parts, dict):
                raise ValueError("parts must be dict")
        total = 0.0
        for part, calories in parts.items():
                total += float(calories)
        return round(total, 1)


def week_pack(recipes):
        "تعبئة أسبوع كامل."
        if not isinstance(recipes, list) or not recipes:
                raise ValueError("recipes must be non-empty list")
        return {"jars": len(recipes) * 5, "days_each": keep_days(False)}


__all__ = [
    "LAYER_ORDER", "KEEP_DAYS", "layers",
    "validate_layers", "keep_days", "jar_calories", "week_pack",
]
