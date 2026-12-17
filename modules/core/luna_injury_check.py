"""luna_injury_check — فحص إصابات بسيط.

علامات خطر وتوصية راحة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

RED_FLAGS = ("sharp_pain", "swelling", "numbness", "instability")


def flag_symptoms(symptoms):
        "الأعراض الخطرة الموجودة من قائمة."
        if not isinstance(symptoms, (list, tuple, set)):
                raise TypeError("symptoms must be a list")
        return [flag for flag in RED_FLAGS if flag in symptoms]


def risk_level(symptoms, pain_scale):
        "مستوى الخطر: none/low/medium/high."
        pain_scale = int(pain_scale)
        if not 0 <= pain_scale <= 10:
                raise ValueError("pain scale out of range")
        flags = len(flag_symptoms(symptoms))
        if flags == 0 and pain_scale <= 2:
                return "none"
        if flags <= 1 and pain_scale <= 4:
                return "low"
        if flags <= 2 and pain_scale <= 7:
                return "medium"
        return "high"


def rest_days(risk):
        "أيام راحة مقترحة لكل مستوى."
        mapping = {"none": 0, "low": 1, "medium": 3, "high": 7}
        if risk not in mapping:
                raise KeyError("unknown risk")
        return mapping[risk]


def can_train(symptoms, pain_scale):
        "هل يُسمح بالتدريب؟"
        return risk_level(symptoms, pain_scale) in ("none", "low")


__all__ = ["RED_FLAGS", "flag_symptoms", "risk_level", "rest_days", "can_train"]
