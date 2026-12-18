"""luna_sandwich_matrix — مصفوفة الساندويتش.

طبقات الساندويتش وسعراته. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

LAYERS = {
    "bread": 140,
    "cheese": 110,
    "turkey": 90,
    "tuna": 120,
    "lettuce": 5,
    "tomato": 8,
    "mayo": 90,
    "hummus": 70,
}


def stack_calories(layers):
        "سعرات الطبقات."
        return sum(LAYERS[layer] for layer in layers)


def needs_veggie(layers):
        "هل ينقص طبق خضار؟"
        veggies = ("lettuce", "tomato")
        return not any(layer in veggies for layer in layers)


def stack_verdict(layers):
        "تصنيف الساندويتش."
        total = stack_calories(layers)
        if total < 300:
            return "light"
        if total <= 500:
            return "moderate"
        return "heavy"


def breadless_options():
        "خيارات بدون خبز (مفتوحة)."
        return sorted(layer for layer in LAYERS if layer != "bread")


def double_check(layers):
        "هل هناك طبقة مكررة؟"
        seen = set()
        for layer in layers:
                if layer in seen:
                        return True
                seen.add(layer)
        return False


__all__ = [
    "LAYERS", "stack_calories", "needs_veggie",
    "stack_verdict", "breadless_options", "double_check",
]
