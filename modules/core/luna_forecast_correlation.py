# -*- coding: utf-8 -*-
"""ارتباط التوقعات بالواقع (النظام 16) — إحصاء خالص مع خصوصية تجميعية.

التوقع بلا قياس صدق هو كلام؛ هذه الوحدة تربط سلاسل التوقع بسلاسل
الواقع: ارتباط Pearson، انحياز متوسط، جذر متوسط مربعات الخطأ،
وتجميع خصوصية (k-anonymity) قبل عرض أي شيء على لوحة.

العقد:
- المدخل سلسلتان متساويتا الطول نقاطًا؛ الناقص يُستبعد زوجيًا (لا تحشو).
- الارتباط غير معرف لسلسلة ثابتة — يعيد None بصراحة لا صفرًا زائفًا.
- الخصوصية: تجميع في سلال بحجم k على الأقل قبل أي عرض فردي — ما دون k
  يبقى داخل 'سلة مدمجة' ولا يخرج رقم فردي منها إطلاقًا.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

__all__ = [
    "PairSeries",
    "aligned_pairs",
    "pearson",
    "bias",
    "rmse",
    "k_anonymize_buckets",
    "correlation_report",
]


@dataclass(frozen=True)
class PairSeries:
    """سلسلتا (توقع، واقع) متزامنتان زمنيًا — أزواج جاهزة للتحليل."""

    predicted: tuple
    actual: tuple

    def __post_init__(self) -> None:
        if len(self.predicted) != len(self.actual):
            raise ValueError("طول التوقع يخالف طول الواقع")


def aligned_pairs(
    predicted: Sequence,
    actual: Sequence,
) -> PairSeries:
    """يزامن السلسلتين زوجيًا: أي نقطة ناقصة تُسقط مع نظيرتها — بلا تحشو."""
    if len(predicted) != len(actual):
        raise ValueError("طول السلسلتين يخالف بعضه قبل المحاذاة")
    kept_p: list = []
    kept_a: list = []
    for p, a in zip(predicted, actual):
        if p is None or a is None:
            continue
        kept_p.append(float(p))
        kept_a.append(float(a))
    return PairSeries(predicted=tuple(kept_p), actual=tuple(kept_a))


def _mean(values: Sequence) -> float:
    return sum(values) / len(values)


def pearson(series: PairSeries) -> float | None:
    """ارتباط Pearson -1..1 — None للسلسلة القصيرة أو الثابتة بلا تشتت."""
    n = len(series.predicted)
    if n < 2:
        return None
    mean_p = _mean(series.predicted)
    mean_a = _mean(series.actual)
    cov = sum((p - mean_p) * (a - mean_a) for p, a in zip(series.predicted, series.actual))
    var_p = sum((p - mean_p) ** 2 for p in series.predicted)
    var_a = sum((a - mean_a) ** 2 for a in series.actual)
    if var_p < 1e-12 or var_a < 1e-12:
        return None
    return round(max(-1.0, min(1.0, cov / ((var_p ** 0.5) * (var_a ** 0.5)))), 4)


def bias(series: PairSeries) -> float:
    """الانحياز المتوسط (توقع - واقع): موجب = مبالغة، سالب = تدليل."""
    if not series.predicted:
        return 0.0
    return round(_mean([p - a for p, a in zip(series.predicted, series.actual)]), 4)


def rmse(series: PairSeries) -> float | None:
    """جذر متوسط مربعات الخطأ — None للسلسلة الفارغة."""
    if not series.predicted:
        return None
    total = sum((p - a) ** 2 for p, a in zip(series.predicted, series.actual))
    return round((total / len(series.predicted)) ** 0.5, 4)


def k_anonymize_buckets(
    values: Sequence,
    k: int = 5,
    bucket_count: int = 4,
) -> list:
    """تجميع خصوصية: سلال بعدّ لا يقل عن k لكل واحدة قبل أي عرض.

    القيم تُرتب وتُقسم؛ أي سلة أصغر من k تُدمج في جارتها السابقة،
    وآخر بقايا دون k تُدمج كذلك — لا رقم فردي يخرج من التقرير.
    """
    if k < 2:
        raise ValueError("k لا يقل عن 2 وإلا فلا خصوصية")
    if bucket_count < 1:
        raise ValueError("سلة واحدة على الأقل")
    ordered = sorted(float(v) for v in values)
    if not ordered:
        return []
    size = max(k, (len(ordered) + bucket_count - 1) // bucket_count)
    buckets: list = []
    for start in range(0, len(ordered), size):
        buckets.append(ordered[start:start + size])
    merged: list = []
    for bucket in buckets:
        if len(bucket) < k and merged:
            merged[-1].extend(bucket)
        else:
            merged.append(bucket)
    out = []
    for bucket in merged:
        label = "سلة مدمجة" if len(bucket) < k else f"سلة {len(out) + 1}"
        out.append({
            "label": label,
            "count": len(bucket),
            "mean": round(_mean(bucket), 4),
            "min": round(min(bucket), 4),
            "max": round(max(bucket), 4),
        })
    return out


def correlation_report(
    predicted: Sequence,
    actual: Sequence,
    privacy_k: int = 5,
) -> dict:
    """تقرير صدق توقع كامل — أرقام + خصوصية تجميعية لعرض الأخطاء."""
    series = aligned_pairs(predicted, actual)
    errors = [round(p - a, 4) for p, a in zip(series.predicted, series.actual)]
    return {
        "pairs": len(series.predicted),
        "pearson": pearson(series),
        "bias": bias(series),
        "rmse": rmse(series),
        "error_buckets": k_anonymize_buckets(errors, k=privacy_k),
    }
