# -*- coding: utf-8 -*-
"""LOKY-072 — مقياس الثقة والشك.

محرك تقدير ثقة صريح: يجمع الأدلة المؤيدة والمعارضة مع موثوقية كل مصدر،
ويُخرج درجة ثقة مع قائمة أسباب الشك الصريحة. لا يفسر النصوص ولا يتصل بأي
خدمة: يستقبل الأدلة جاهزة من المتصل. صفر اعتماديات خارجية.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

# أوزان افتراضية قابلة للضبط صراحة
DEFAULT_SOURCE_RELIABILITY = 0.5          # مصدر غير معروف = محايد
CONTRADICTION_WEIGHT = 1.25               # الدليل المعارض أثقل نفسيًا
CONFIRM_THRESHOLD = 0.75                  # فوقه: مؤكد
DOUBT_THRESHOLD = 0.4                     # تحته: مشكوك فيه
BACKGROUND_PRIOR = 0.05                   # شك خلفي ثابت: لا ثقة كاملة بلا مقابلة


@dataclass
class Evidence:
    """دليل واحد: هل يدعم الادعاء أم يعارضه، ومن أي مصدر وبأي قوة."""
    text: str
    supports: bool
    source_reliability: float = DEFAULT_SOURCE_RELIABILITY  # 0..1
    strength: float = 0.5                                   # 0..1 قوة الدليل ذاته

    def __post_init__(self) -> None:
        for name, v in (("source_reliability", self.source_reliability), ("strength", self.strength)):
            if not 0.0 <= v <= 1.0:
                raise ValueError(f"{name} يجب أن يكون بين 0 و1 (قيمة فعلية: {v})")


@dataclass
class ConfidenceVerdict:
    """نتيجة التقييم: الدرجة + الحكم + أسباب الشك الصريحة."""
    claim: str
    score: float
    label: str                  # confirmed / plausible / doubtful / insufficient_evidence
    doubt_reasons: List[str] = field(default_factory=list)
    evidence_count: int = 0


class ConfidenceMeter:
    """مقياس الثقة: يحسب درجة محددة حتمية من الأدلة، ويصرّح بأسباب الشك."""

    def __init__(
        self,
        source_registry: Optional[Dict[str, float]] = None,
        confirm_threshold: float = CONFIRM_THRESHOLD,
        doubt_threshold: float = DOUBT_THRESHOLD,
    ) -> None:
        self._sources = dict(source_registry or {})
        self.confirm_threshold = confirm_threshold
        self.doubt_threshold = doubt_threshold

    def register_source(self, name: str, reliability: float) -> None:
        """تسجيل موثوقية مصدر بالاسم (0..1)."""
        if not 0.0 <= reliability <= 1.0:
            raise ValueError("موثوقية المصدر بين 0 و1 فقط")
        self._sources[name] = reliability

    def evaluate(self, claim: str, evidence: List[Evidence]) -> ConfidenceVerdict:
        """تقييم ادعاء واحد ضد قائمة أدلة. حتمي بالكامل وقابل للتفسير."""
        if not evidence:
            return ConfidenceVerdict(
                claim=claim, score=0.0, label="insufficient_evidence",
                doubt_reasons=["لا يوجد أي دليل مقدم"], evidence_count=0,
            )
        support = 0.0
        oppose = 0.0
        doubts: List[str] = []
        low_rel_count = 0
        for ev in evidence:
            rel = ev.source_reliability
            w = rel * ev.strength
            if rel < 0.3:
                low_rel_count += 1
                doubts.append(f"مصدر ضعيف الموثوقية ({rel:.2f}): {ev.text[:40]}")
            if ev.supports:
                support += w
            else:
                oppose += w * CONTRADICTION_WEIGHT
        total = support + oppose
        if total == 0.0:
            return ConfidenceVerdict(
                claim=claim, score=0.0, label="insufficient_evidence",
                doubt_reasons=["كل الأدلة صفرية القوة"], evidence_count=len(evidence),
            )
        score = support / (support + oppose + BACKGROUND_PRIOR)
        if oppose > 0:
            doubts.append(f"يوجد أدلة معارضة بوزن {oppose:.2f} مقابل دعم {support:.2f}")
        if low_rel_count == len(evidence):
            doubts.append("كل الأدلة من مصادر ضعيفة الموثوقية")
        if score >= self.confirm_threshold:
            label = "confirmed"
        elif score <= self.doubt_threshold:
            label = "doubtful"
        else:
            label = "plausible"
            doubts.append("الدرجة المتوسطة: لا تأكيد ولا نفي كافٍ")
        return ConfidenceVerdict(
            claim=claim, score=round(score, 4), label=label,
            doubt_reasons=doubts, evidence_count=len(evidence),
        )

    def compare(self, claim_a: str, ev_a: List[Evidence], claim_b: str, ev_b: List[Evidence]) -> Dict[str, object]:
        """مقارنة ادعاءين: أيهما أقوى دليلًا، مع تصريح الفارق."""
        va = self.evaluate(claim_a, ev_a)
        vb = self.evaluate(claim_b, ev_b)
        winner = "tie" if abs(va.score - vb.score) < 0.05 else (claim_a if va.score > vb.score else claim_b)
        return {"a": va.score, "b": vb.score, "winner": winner,
                "margin": round(abs(va.score - vb.score), 4)}
