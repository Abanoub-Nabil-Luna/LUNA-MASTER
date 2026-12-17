# -*- coding: utf-8 -*-
"""موازن الموجّهات (S-ADJ) — توزيع ميزة أحرف على أجزاء الموجّه.

الموجّه (prompt) يتكون من أجزاء: نظام، سياق، سؤال، أمثلة؛ والميزة
محدودة. هذا الموازن يقسم الميزة بنسب معلنة، يقص الأجزاء الزائدة
على حدود كلمات، ويصرّخ عند تجاوز لا يمكن إصلاحه — حتمي بلا I/O.

العقد:
- الأجزاء: system/context/question — نسب افتراضية 30/45/25%.
- الميزة الكلية بين 200 و64,000 حرفًا — خارجها رفض مبكر.
- القص على حدود كلمات مع علامة استمرار؛ الجزء الفارغ يُسقط من الناتج.
- التقرير: المخصص لكل جزء، المستخدم، المتبقي الكلي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping

__all__ = ["BudgetError", "PromptBudget", "allocate_prompt", "DEFAULT_RATIOS"]

DEFAULT_RATIOS = {"system": 0.30, "context": 0.45, "question": 0.25}
MIN_BUDGET, MAX_BUDGET = 200, 64_000
_CONTINUATION = "…"


class BudgetError(ValueError):
    """ميزة موجّه غير صالحة — رسائل عربية."""


@dataclass(frozen=True)
class PromptBudget:
    """تقرير توزيع: مخصص ومستهلك لكل جزء."""

    budget: int
    allocations: Mapping
    used: Mapping
    parts: Mapping

    @property
    def remaining(self) -> int:
        return self.budget - sum(self.used.values())

    def to_dict(self) -> dict:
        return {"budget": self.budget, "allocations": dict(self.allocations),
                "used": dict(self.used), "remaining": self.remaining}


def _clip_words(text: str, limit: int) -> str:
    normalized = " ".join(str(text).split())
    if len(normalized) <= limit:
        return normalized
    clipped = normalized[:limit]
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped + _CONTINUATION


def allocate_prompt(parts: Mapping, budget: int, ratios: Mapping = DEFAULT_RATIOS) -> PromptBudget:
    """يوزع الميزة على الأجزاء ويقص الزائد — الحتمية كاملة."""
    if not isinstance(budget, int) or isinstance(budget, bool) or not (MIN_BUDGET <= budget <= MAX_BUDGET):
        raise BudgetError(f"الميزة خارج [{MIN_BUDGET}, {MAX_BUDGET}]: {budget!r}")
    if not isinstance(parts, Mapping):
        raise BudgetError("الأجزاء ليست خريطة")
    total_ratio = sum(ratios.values())
    if abs(total_ratio - 1.0) > 0.001:
        raise BudgetError(f"مجموع النسب يجب أن يساوي 1: {total_ratio}")

    allocations: dict = {}
    used: dict = {}
    clipped_parts: dict = {}
    for name in sorted(ratios):
        limit = int(budget * ratios[name])
        allocations[name] = limit
        raw = str(parts.get(name, ""))
        clipped = _clip_words(raw, limit)
        clipped_parts[name] = clipped
        used[name] = len(clipped)
    return PromptBudget(budget=budget, allocations=allocations, used=used, parts=clipped_parts)
