# -*- coding: utf-8 -*-
"""نموذج لوحة الاسترجاع (النظام 49b) — تجهيز عناصر عرض للـ ViewModel.

لوحة الاسترجاع (RAG) تحتاج عناصر عرض جاهزة: نص مقطوع، درجة، مصدر،
وشارة ثقة — هذه الوحدة تحوّل نتائج الاسترجاع الخام إلى صفوف لوحة
حتمية محققة الحدود (طول نص، طفل درجة)، وتخفي درجات الدون-الحد.

العقد:
- عنصر استرجاع: {doc_id, chunk_id, text, score, source}.
- التقطيع: النص يُقص لحد معلن عند حدود كلمات — لا كلمة مقطوعة نصفيًا.
- الثقة: score ≥ 0.75 عالية، ≥ 0.45 متوسطة، وإلا منخفضة.
- الأمان: عناصر بدرجة خارج [0,1] أو نص فارغ تُتخطى وتُحصى في rejected.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["RetrievalRow", "build_panel_rows", "confidence_label", "MAX_TEXT_LENGTH"]

MAX_TEXT_LENGTH = 220
HIGH = 0.75
MEDIUM = 0.45


class PanelError(ValueError):
    """لوحة استرجاع غير صالحة — رسائل عربية."""


@dataclass(frozen=True)
class RetrievalRow:
    """صف لوحة جاهز للعرض: معرفات + نص مقصوص + ثقة."""

    doc_id: str
    chunk_id: str
    display_text: str
    score: float
    source: str
    confidence: str

    def to_dict(self) -> dict:
        return {"doc_id": self.doc_id, "chunk_id": self.chunk_id,
                "display_text": self.display_text, "score": self.score,
                "source": self.source, "confidence": self.confidence}


def confidence_label(score: float) -> str:
    """شارة الثقة من الدرجة — حدود معلنة، حتمية."""
    if score >= HIGH:
        return "عالية"
    if score >= MEDIUM:
        return "متوسطة"
    return "منخفضة"


def _clip_text(text: str, limit: int = MAX_TEXT_LENGTH) -> str:
    """قص عند حدود كلمات — لا نص نصف كلمة، وبعلامة تدل على الاستمرار."""
    normalized = " ".join(str(text).split())
    if len(normalized) <= limit:
        return normalized
    clipped = normalized[:limit]
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped + "…"


def build_panel_rows(results: Iterable, min_score: float = 0.0) -> dict:
    """يبني صفوف اللحة من نتائج خام — التالف يتخطى ويُحصى، لا انهيار."""
    if not (0.0 <= min_score <= 1.0):
        raise PanelError(f"حد الدنيا خارج [0,1]: {min_score!r}")
    rows: list = []
    rejected: list = []
    for index, result in enumerate(results):
        if not isinstance(result, Mapping):
            rejected.append(f"{index}: ليس خريطة")
            continue
        doc_id = str(result.get("doc_id", "")).strip()
        chunk_id = str(result.get("chunk_id", "")).strip()
        text = str(result.get("text", "")).strip()
        score = result.get("score")
        source = str(result.get("source", "")).strip()
        if not doc_id or not chunk_id:
            rejected.append(f"{index}: معرفات ناقصة")
            continue
        if not isinstance(score, (int, float)) or isinstance(score, bool):
            rejected.append(f"{index}: درجة غير رقمية")
            continue
        if not (0.0 <= float(score) <= 1.0):
            rejected.append(f"{index}: درجة خارج [0,1]")
            continue
        if not text:
            rejected.append(f"{index}: نص فارغ")
            continue
        if float(score) < min_score:
            rejected.append(f"{index}: دون الحد")
            continue
        score_value = float(score)
        rows.append(RetrievalRow(
            doc_id=doc_id,
            chunk_id=chunk_id,
            display_text=_clip_text(text),
            score=score_value,
            source=source or "مجهول",
            confidence=confidence_label(score_value),
        ))
    rows.sort(key=lambda row: (-row.score, row.doc_id, row.chunk_id))
    return {"rows": rows, "rejected": rejected, "kept": len(rows), "dropped": len(rejected)}
