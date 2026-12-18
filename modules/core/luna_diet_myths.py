"""luna_diet_myths — خرافات الحمية.

تصحيح خرافات التغذية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MYTHS = {
    "carbs_after_8": True,
    "detox_teas": True,
    "breakfast_mandatory": True,
    "protein_kidney_damage": True,
    "water_before_meals": False,
}

EXPLANATIONS = {
    "carbs_after_8": "المهم إجمالي السعرات لا توقيتها",
    "detox_teas": "الكبد والكلى يزيلان السموم طبيعيًا",
    "breakfast_mandatory": "الوجبة الأولى مرنة حسب الشخص",
    "protein_kidney_damage": "البروتين آمن للأصحاء ضمن المعتاد",
    "water_before_meals": "قد تساعد على الشبع باعتدال",
}


def is_myth(claim):
        "هل الادعاء خرافة؟"
        if claim not in MYTHS:
                raise KeyError("unknown claim")
        return MYTHS[claim]


def myth_count():
        "عدد الخرافات في الفهرس."
        return sum(1 for verdict in MYTHS.values() if verdict)


def explain(claim):
        "شرح الادعاء."
        if claim not in EXPLANATIONS:
                raise KeyError("unknown claim")
        return EXPLANATIONS[claim]


def busted(claims):
        "قائمة الخرافات من بين الادعاءات."
        output = []
        for claim in claims:
                if claim not in MYTHS:
                        raise KeyError("unknown claim")
                if MYTHS[claim]:
                        output.append(claim)
        return output


def facts():
        "قائمة الشروح للخرافات فقط."
        return [EXPLANATIONS[claim] for claim in MYTHS if MYTHS[claim]]


__all__ = [
    "MYTHS", "EXPLANATIONS", "is_myth",
    "myth_count", "explain", "busted", "facts",
]
