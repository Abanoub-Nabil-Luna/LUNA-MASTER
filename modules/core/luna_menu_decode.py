"""luna_menu_decode — فك شيفرة المنيو.

قراءة أوصاف الأطباق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

RED_WORDS = ("crispy", "creamy", "fried", "smothered", "glazed")
GREEN_WORDS = ("grilled", "steamed", "roasted", "baked", "fresh")


def decode_dish(description):
        "قراءة وصف الطبق."
        description = str(description).lower()
        if not description:
                raise ValueError("empty description")
        reds = [word for word in RED_WORDS if word in description]
        greens = [word for word in GREEN_WORDS if word in description]
        return {"red_flags": reds, "green_flags": greens}


def healthiness(description):
        "مؤشر صحة مبسط."
        decoded = decode_dish(description)
        score = 5 + len(decoded["green_flags"]) - len(decoded["red_flags"])
        return max(0, min(score, 10))


def cooking_method(description):
        "طريقة الطهي الأولى المذكورة أو None."
        description = str(description).lower()
        for word in GREEN_WORDS + RED_WORDS:
                if word in description:
                        return word
        return None


def suspicious_healthy(description):
        "هل الوصف يدّعي الصحة رغم الكلمات الحمراء؟"
        decoded = decode_dish(description)
        text = str(description).lower()
        claimed = "healthy" in text or "salad" in text
        return claimed and len(decoded["red_flags"]) > 0


__all__ = [
    "RED_WORDS", "GREEN_WORDS", "decode_dish",
    "healthiness", "cooking_method", "suspicious_healthy",
]
