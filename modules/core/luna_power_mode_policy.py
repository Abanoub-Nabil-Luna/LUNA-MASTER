# -*- coding: utf-8 -*-
"""سياسة وضع الطاقة (S-ADJ) — ضبط سلوك النظام حسب مصدر الطاقة.

على البطارية يجب تقليل العمل الخلفي؛ هذه السياسة تقرر مستوى
النشاط المسموح من (مصدر الطاقة، نسبة الشحن، وضع المستخدم) بقواعد
معلنة — حتمية وبلا I/O وبلا قراءة بطارية فعلية هنا.

العقد:
- المصدر: ac/battery؛ المستوى 0-100؛ الوضع: performance/balanced/saver.
- القرار: full/reduced/minimal — البطارية دون 20% تفرض minimal.
- المستخدم يستطيع فرض saver دائمًا (force_saver) — لا تجاوز للحد الحرج.
- قيم خارج المدى ⇒ خطأ صريح (لا تخمين).
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["PowerError", "PowerDecision", "decide_power_mode", "CRITICAL_BATTERY"]

CRITICAL_BATTERY = 20


class PowerError(ValueError):
    """مدخل وضع طاقة غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class PowerDecision:
    """قرار نشاط: المستوى + الأسباب بالترتيب."""

    level: str
    reasons: tuple

    def to_dict(self) -> "dict":
        return {"level": self.level, "reasons": list(self.reasons)}


def decide_power_mode(
    source: str,
    battery_percent: int,
    user_mode: str = "balanced",
    force_saver: bool = False,
) -> PowerDecision:
    """يقرر مستوى النشاط — القواعد بترتيب أولوية: حرج > مستخدم > مصدر."""
    source = str(source).strip().lower()
    if source not in ("ac", "battery"):
        raise PowerError(f"مصدر غير معروف: {source!r}")
    if not isinstance(battery_percent, int) or isinstance(battery_percent, bool) or not (0 <= battery_percent <= 100):
        raise PowerError(f"نسبة الشحن بين 0 و100: {battery_percent!r}")
    user_mode = str(user_mode).strip().lower()
    if user_mode not in ("performance", "balanced", "saver"):
        raise PowerError(f"وضع مستخدم غير معروف: {user_mode!r}")

    reasons: "list" = []
    if source == "battery" and battery_percent < CRITICAL_BATTERY:
        reasons.append(f"بطارية حرجة: {battery_percent}% < {CRITICAL_BATTERY}%")
        return PowerDecision("minimal", tuple(reasons))
    if force_saver:
        reasons.append("المستخدم فرض وضع التوفير")
        return PowerDecision("minimal", tuple(reasons))
    if user_mode == "saver":
        reasons.append("وضع المستخدم: توفير")
        return PowerDecision("minimal", tuple(reasons))
    if source == "battery":
        reasons.append(f"على البطارية عند {battery_percent}%")
        if user_mode == "performance":
            reasons.append("أداء مطلوب — تخفيض جزئي فقط")
            return PowerDecision("reduced", tuple(reasons))
        reasons.append("وضع متوازن على البطارية")
        return PowerDecision("reduced", tuple(reasons))
    if user_mode == "performance":
        reasons.append("على التيار مع طلب أداء")
        return PowerDecision("full", tuple(reasons))
    reasons.append("على التيار")
    return PowerDecision("full", tuple(reasons))


def describe_allowed_tasks(level: str) -> tuple:
    """المهام المسموحة لكل مستوى — خريطة معلنة، مستوى غريب يرفض."""
    allowed = {
        "full": ("sync", "indexing", "analysis", "uploads"),
        "reduced": ("sync", "analysis"),
        "minimal": ("sync",),
    }
    level = str(level).strip().lower()
    if level not in allowed:
        raise PowerError(f"مستوى غير معروف: {level!r}")
    return allowed[level]
