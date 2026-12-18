"""luna_supplement_schedule — جدول المكملات.

تنظيم مواعيد المكملات الغذائية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

TIMING_RULES = {
    "vitamin_d": "with_fat",
    "vitamin_c": "any_time",
    "iron": "empty_stomach",
    "calcium": "with_meal",
    "omega3": "with_meal",
}


def timing_for(supplement):
        "توقيت المكمل."
        if supplement not in TIMING_RULES:
                raise KeyError("unknown supplement")
        return TIMING_RULES[supplement]


def conflict_check(supplements):
        "التعارضات."
        if not isinstance(supplements, list):
                raise ValueError("supplements must be a list")
        conflicts = []
        for s in supplements:
                if s not in TIMING_RULES:
                        raise KeyError("unknown supplement")
        if "iron" in supplements and "calcium" in supplements:
                conflicts.append(("iron", "calcium"))
        if "iron" in supplements and "vitamin_d" in supplements:
                conflicts.append(("iron", "vitamin_d"))
        return conflicts


def daily_slots(supplements):
        "مواعيد اليوم."
        if not isinstance(supplements, list) or not supplements:
                raise ValueError("supplements must be non-empty list")
        slots = {}
        for s in supplements:
                if s not in TIMING_RULES:
                        raise KeyError("unknown supplement")
                slots.setdefault(TIMING_RULES[s], []).append(s)
        return slots


def morning_or_evening(supplement):
        "صباحي أم مسائي."
        timing = timing_for(supplement)
        if timing == "empty_stomach":
            return "morning"
        if timing == "with_fat":
            return "evening"
        return "either"


__all__ = [
    "TIMING_RULES", "timing_for", "conflict_check",
    "daily_slots", "morning_or_evening",
]
