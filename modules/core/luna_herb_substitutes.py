"""luna_herb_substitutes — بدائل الأعشاب.

استبدال الأعشاب والتوابل الخضراء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SUBSTITUTES = {
    "basil": ["oregano", "thyme"],
    "parsley": ["cilantro", "dill"],
    "cilantro": ["parsley"],
    "mint": ["basil"],
    "rosemary": ["thyme"],
    "thyme": ["oregano"],
    "dill": ["parsley"],
}

FRESH_TO_DRY = 3.0


def substitute(herb):
        "بدائل مباشرة لعشبة."
        if herb not in SUBSTITUTES:
                raise KeyError("unknown herb")
        return list(SUBSTITUTES[herb])


def fresh_to_dry(grams_fresh):
        "تحويل طازج إلى مجفف (الأقل كثافة ×3)."
        grams_fresh = float(grams_fresh)
        if grams_fresh < 0:
                raise ValueError("negative grams")
        return round(grams_fresh / FRESH_TO_DRY, 2)


def dry_to_fresh(grams_dry):
        "تحويل مجفف إلى طازج."
        grams_dry = float(grams_dry)
        if grams_dry < 0:
                raise ValueError("negative grams")
        return round(grams_dry * FRESH_TO_DRY, 2)


def swap_chain(herb, depth=2):
        "سلسلة بدائل بعمق محدد."
        if herb not in SUBSTITUTES:
                raise KeyError("unknown herb")
        depth = int(depth)
        if depth <= 0:
                raise ValueError("depth must be positive")
        chain = [herb]
        current = herb
        for _step in range(depth):
                alternatives = SUBSTITUTES.get(current)
                if not alternatives:
                        break
                current = alternatives[0]
                chain.append(current)
        return chain


__all__ = [
    "SUBSTITUTES", "FRESH_TO_DRY", "substitute",
    "fresh_to_dry", "dry_to_fresh", "swap_chain",
]
