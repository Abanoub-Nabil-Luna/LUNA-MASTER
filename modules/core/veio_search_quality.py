# -*- coding: utf-8 -*-
"""جودة نتائج البحث العميق (النظام 7) — تقييم خالص لدفعة نتائج.

البحث العميق يجمع نتائج من مصادر؛ هذا المُقيّم يحكم الدفعة قبل عرضها:
تغطية استعلام، تكرار محتوى، حداثة موثقة، وتنوع مصادر — درجة مركبة
شفافة المعاملات، بلا شبكة ولا I/O.

العقد:
- نتيجة: {result_id, title, snippet, url, source, fetched_at}.
- التقييم: (تغطية 40%، تنوع 25%، حداثة 20%، نظافة تكرار 15%).
- الحداثة تحتاج الآن مررًا (ساعة معلمة) — لا ساعة داخل التقييم.
- المكرر: نفس العنوان بعد تطبيع — أول واحد يبقى والبقية مكررات.
"""
from __future__ import annotations

import re
from typing import Iterable, Mapping

from modules.core.veio_event_query import parse_ts

__all__ = ["evaluate_results", "quality_score", "dedupe_results", "STALE_DAYS"]

STALE_DAYS = 30
_WEIGHTS = {"coverage": 0.40, "diversity": 0.25, "freshness": 0.20, "dedupe": 0.15}
_TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]{2,}")


def _tokens(text: str) -> set:
    return {t.lower() for t in _TOKEN_RE.findall(text or "")}


def _normalize_title(title: str) -> str:
    return " ".join(str(title).strip().lower().split())


def dedupe_results(results: Iterable) -> dict:
    """إزالة تكرار العنوان المطبوع — الأول يبقى والبقية تُحصى."""
    seen: dict = {}
    unique: list = []
    duplicates: list = []
    for result in results:
        if not isinstance(result, Mapping):
            continue
        key = _normalize_title(str(result.get("title", "")))
        if not key:
            continue
        if key in seen:
            duplicates.append(str(result.get("result_id", "")))
        else:
            seen[key] = True
            unique.append(dict(result))
    return {"unique": unique, "duplicate_ids": duplicates,
            "dropped": len(duplicates), "kept": len(unique)}


def evaluate_results(
    results: Iterable,
    query: str,
    now_iso: str = "",
    max_age_days: int = STALE_DAYS,
) -> dict:
    """تقييم كامل لدفعة نتائج مقابل استعلام — تقرير شفاف بالمكوّنات."""
    items = [r for r in results if isinstance(r, Mapping)]
    if not items:
        return {"count": 0, "score": 0.0, "components": {},
                "duplicate_ids": [], "stale_ids": [], "note": "لا نتائج"}

    deduped = dedupe_results(items)
    unique = deduped["unique"]
    query_tokens = _tokens(query)
    covered = sum(
        1 for r in unique
        if query_tokens and query_tokens & (_tokens(str(r.get("title", ""))) | _tokens(str(r.get("snippet", ""))))
    )
    coverage = covered / len(query_tokens) if query_tokens else 1.0

    sources = {str(r.get("source", "")).strip() or "مجهول" for r in unique}
    diversity = min(1.0, len(sources) / max(1, min(3, len(unique))))

    now_ts = parse_ts(now_iso) if now_iso else None
    stale_ids: list = []
    fresh = 0
    for r in unique:
        fetched = parse_ts(r.get("fetched_at"))
        if fetched is None:
            stale_ids.append(str(r.get("result_id", "")))
            continue
        if now_ts is not None:
            age_days = (now_ts - fetched).days
            if age_days <= max_age_days:
                fresh += 1
        else:
            fresh += 1
    freshness = fresh / len(unique) if unique else 0.0

    dedupe_ratio = deduped["kept"] / len(items) if items else 1.0

    components = {
        "coverage": round(coverage, 3),
        "diversity": round(diversity, 3),
        "freshness": round(freshness, 3),
        "dedupe": round(dedupe_ratio, 3),
    }
    score = sum(components[name] * weight for name, weight in _WEIGHTS.items())
    return {
        "count": len(items),
        "kept": deduped["kept"],
        "score": round(score * 100, 1),
        "components": components,
        "duplicate_ids": deduped["duplicate_ids"],
        "stale_ids": stale_ids,
        "weights": dict(_WEIGHTS),
    }


def quality_score(evaluation: Mapping) -> float:
    """الدرجة المركبة من تقرير — حارس ضد تقارير ناقصة (بلا صمت)."""
    components = evaluation.get("components")
    if not isinstance(components, Mapping) or not components:
        raise ValueError("تقرير بلا مكوّنات لا يُنقّط")
    score = evaluation.get("score")
    if not isinstance(score, (int, float)):
        raise ValueError("تقرير بلا درجة")
    return float(score)
