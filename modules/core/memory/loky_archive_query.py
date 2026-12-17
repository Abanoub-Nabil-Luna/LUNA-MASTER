# -*- coding: utf-8 -*-
"""استعلام أرشيف الذاكرة (النظام 49) — تخطيط استعلام خالص فوق فهرس الدفتر.

طبقة الفهرسة موجودة (loky_archive_index)؛ هذا الاستعلام يضيف طبقة
قرار: يبني خطة استعلام من سؤال المستخدم (حدود، فلاتر، خصوصية)،
يرتّب المرشحين، ويطبق بوابات خصوصية قبل إرجاع أي مقطع للعرض.

العقد:
- المدخل سجلات أرشيف {entry_id, title, body, tags, ts, sensitivity}.
- sensitivity: public | internal | private — private لا يُعرض أصلًا
  إلا ببوابة موافقة صريحة (قيمة معلمة)، وإلا يُحصى في gated_count.
- الترتيب: مطابقة الوسوم أولًا ثم حداثة الطابع ثم المعرف — بلا عشوائية.
- لا I/O: الفهرس الحي يمرر سجلاته إلى هنا كقوائم خالصة.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence

__all__ = [
    "SENSITIVITIES",
    "ArchiveQuery",
    "ArchiveResult",
    "validate_query",
    "search_entries",
    "privacy_report",
]

SENSITIVITIES = ("public", "internal", "private")


class ArchiveQueryError(ValueError):
    """استعلام أرشيف غير صالح."""


@dataclass(frozen=True)
class ArchiveQuery:
    """استعلام أرشيف صريح: نص + وسوم + حدود + بوابة الخصوصية."""

    text: str = ""
    tags: tuple = ()
    include_private: bool = False
    limit: int = 20
    offset: int = 0

    def __post_init__(self) -> None:
        if self.limit < 1:
            raise ArchiveQueryError("limit على الأقل 1")
        if self.offset < 0:
            raise ArchiveQueryError("offset لا يقبل سالبًا")


@dataclass(frozen=True)
class ArchiveResult:
    """نتيجة بحث: مقاطع مسموحة + عدّادات شفافة (مُبوَّب/مُفلتر)."""

    entries: tuple
    returned: int
    gated_count: int
    filtered_count: int
    total_scanned: int


def validate_query(query: ArchiveQuery) -> list:
    """مشاكل الاستعلام — قائمة فارغة تعني صالحًا."""
    problems: list = []
    if query.text is None or not isinstance(query.text, str):
        problems.append("نص الاستعلام مطلوب نصًا")
    for tag in query.tags:
        if not isinstance(tag, str) or not tag.strip():
            problems.append(f"وسم غير صالح: {tag!r}")
    return problems


def _entry_score(entry: Mapping, text_lower: str, tags_lower: tuple) -> tuple:
    """مفتاح ترتيب: (وسوم مطابقة، تطابق نص العنوان، حداثة، معرف)."""
    entry_tags = tuple(str(t).lower() for t in (entry.get("tags") or []) if isinstance(t, str))
    tag_matches = sum(1 for tag in tags_lower if tag in entry_tags)
    title = str(entry.get("title", "")).lower()
    title_match = 1 if text_lower and text_lower in title else 0
    body = str(entry.get("body", "")).lower()
    body_match = 1 if text_lower and text_lower in body else 0
    ts = str(entry.get("ts", ""))
    entry_id = str(entry.get("entry_id", ""))
    return (tag_matches, title_match + body_match, ts, entry_id)


def search_entries(
    entries: Iterable[Mapping],
    query: ArchiveQuery,
) -> ArchiveResult:
    """بحث الأرشيف ببوابات خصوصية وترتيب حتمي — لا سجل خاص يسرّب."""
    problems = validate_query(query)
    if problems:
        raise ArchiveQueryError("استعلام غير صالح: " + "؛ ".join(problems))
    text_lower = query.text.strip().lower()
    tags_lower = tuple(t.strip().lower() for t in query.tags)
    gated = 0
    candidates: list = []
    scanned = 0
    for entry in entries:
        scanned += 1
        if not isinstance(entry, Mapping):
            continue
        sensitivity = str(entry.get("sensitivity", "internal"))
        if sensitivity not in SENSITIVITIES:
            sensitivity = "internal"
        if sensitivity == "private" and not query.include_private:
            gated += 1
            continue
        if text_lower:
            haystack = " ".join([
                str(entry.get("title", "")),
                str(entry.get("body", "")),
            ]).lower()
            tag_text = " ".join(str(t).lower() for t in (entry.get("tags") or [])).lower()
            if text_lower not in haystack and not any(text_lower in tag_text for _ in [0]):
                continue
        if tags_lower:
            entry_tags = {str(t).lower() for t in (entry.get("tags") or [])}
            if not any(tag in entry_tags for tag in tags_lower):
                continue
        candidates.append(entry)
    candidates.sort(key=lambda e: _entry_score(e, text_lower, tags_lower), reverse=True)
    window = candidates[query.offset: query.offset + query.limit]
    return ArchiveResult(
        entries=tuple(dict(e) for e in window),
        returned=len(window),
        gated_count=gated,
        filtered_count=len(candidates),
        total_scanned=scanned,
    )


def privacy_report(entries: Iterable[Mapping]) -> dict:
    """توزيع الحساسية — أساس لوحة خصوصية الأرشيف بلا كشف محتوى."""
    counts: dict = {level: 0 for level in SENSITIVITIES}
    unknown = 0
    for entry in entries:
        if not isinstance(entry, Mapping):
            unknown += 1
            continue
        level = str(entry.get("sensitivity", ""))
        if level in counts:
            counts[level] += 1
        else:
            unknown += 1
    return {**counts, "unknown": unknown}
