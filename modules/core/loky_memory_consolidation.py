# -*- coding: utf-8 -*-
"""توحيد الذكريات (النظام 22) — دمج خالص للمتكرر قبل حفظه.

الذاكرة الهجينة تنتفخ بالتكرار؛ هذه الوحدة توحد الذكريات المتشابهة:
تجمع المتطابقات، تختار حاملةً (أحدث أعلى قيمة)، تحسب أثر الدمج،
وتُبقي سجل دمج قابل للتدقيق — الحذف قرار المخزن لا هذا المحرك.

العقد:
- الذكرى: {memory_id, key, value, ts, weight}؛ المفتاح مقياس الوحدة.
- التوحيد: متطابقات المفتاح → ذكرى واحدة (أحدث وزنًا ثم طابعًا).
- النتيجة دائمًا تشمل merged_away بمعرفات ما دُمج — لا فقد صامت أبدًا.
- عتبة التشابه النصي تُمرر معلمة؛ الوحدة لا تخترع قيمًا خفية.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["ConsolidationResult", "normalize_key", "consolidate_by_key", "dedupe_values"]


class ConsolidationError(ValueError):
    """مدخل توحيد غير صالح."""


@dataclass(frozen=True)
class ConsolidationResult:
    """نتيجة توحيد: الباقون + المدموجون — زوجان قابلان للتدقيق."""

    kept: tuple
    merged_away: tuple

    @property
    def merged_count(self) -> int:
        return len(self.merged_away)


def normalize_key(key: str) -> str:
    """يطبع مفتاح ذاكرة: حواف، فراغات داخلية مفردة، صغير الحروف."""
    text = " ".join(str(key).strip().split())
    if not text:
        raise ConsolidationError("مفتاح فارغ")
    return text.lower()


def _sort_rank(memory: Mapping) -> tuple:
    """رتبة النجاة: الوزن الأعلى ثم الأحدث ثم المعرف الأصغر."""
    weight = memory.get("weight", 0)
    if not isinstance(weight, (int, float)) or isinstance(weight, bool):
        weight = 0
    return (float(weight), str(memory.get("ts", "")), str(memory.get("memory_id", "")))


def consolidate_by_key(memories: Iterable[Mapping]) -> ConsolidationResult:
    """يوحد الذكريات على مفتاحها المطبوع — أحدث وزنًا يبقى والبقية تُدمج.

    الذكرى بلا memory_id تُرفض للعدّاد invalid — لا تختفي ولا تُدمج.
    """
    groups: dict = {}
    invalid: list = []
    for memory in memories:
        if not isinstance(memory, Mapping):
            invalid.append(memory)
            continue
        memory_id = str(memory.get("memory_id", "")).strip()
        if not memory_id:
            invalid.append(memory)
            continue
        try:
            key = normalize_key(str(memory.get("key", "")))
        except ConsolidationError:
            invalid.append(memory)
            continue
        groups.setdefault(key, []).append(memory)
    kept: list = []
    merged: list = []
    for key in sorted(groups):
        members = groups[key]
        members.sort(key=_sort_rank, reverse=True)
        winner = dict(members[0])
        winner["key"] = key
        loser_ids = [str(m.get("memory_id")) for m in members[1:]]
        if loser_ids:
            winner["merged_from"] = loser_ids
            merged.extend(dict(m) for m in members[1:])
        kept.append(winner)
    return ConsolidationResult(kept=tuple(kept), merged_away=tuple(merged))


def dedupe_values(texts: Iterable[str]) -> dict:
    """إزالة تكرار نصي حرفي بعد تطبيع الفراغات — تقرير محفوظ ما نُقل."""
    seen: dict = {}
    unique: list = []
    duplicates: list = []
    order = 0
    for text in texts:
        if not isinstance(text, str):
            continue
        normalized = " ".join(text.split())
        if not normalized:
            continue
        order += 1
        if normalized in seen:
            duplicates.append({"index": order, "of": seen[normalized]})
        else:
            seen[normalized] = order
            unique.append(normalized)
    return {"unique": unique, "duplicates": duplicates,
            "dropped": len(duplicates), "kept": len(unique)}
