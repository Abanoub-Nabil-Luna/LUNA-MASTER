# -*- coding: utf-8 -*-
"""مقاييس جودة مهام الإدراك (النظام 2) — حساب خالص بلا I/O ولا شبكة.

الخطوة التالية الموثقة للنظام 2 في سجل التدقيق هي «قياس جودة الإجابات على
مهام حقيقية». هذه الوحدة هي محرك القياس: سلّم تقييم موزون، تجميع سلاسل
زمنية، كشف انحدار مقابل خط أساس، وأسوأ البنود للمراجعة البشرية.

العقد:
- المدخل سجلات تقييم خام (Mapping) بحقول: task_id, ts, dimensions{...}.
- كل الحسابات تُعيد بنى جديدة؛ لا يُعدل المدخل ولا يُكتب ملف.
- أي سجل تالف يُحصى في invalid_count ولا يُرمى ولا يُفشل التجميع.
- الأوزان تُطبَّع داخليًا؛ فلو جمعت الأوزان إلى غير 1 يبقى الإجمالي 0..100.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Sequence

__all__ = [
    "Rubric",
    "DEFAULT_RUBRIC",
    "validate_record",
    "score_record",
    "aggregate",
    "series_by_day",
    "detect_regressions",
    "worst_items",
]

DIMENSIONS = ("correctness", "completeness", "latency", "safety")


@dataclass(frozen=True)
class Rubric:
    """سلّم تقييم: وزن لكل بُعد، ويُطبَّع عند البناء."""

    weights: Mapping[str, float]

    def __post_init__(self) -> None:
        missing = [d for d in DIMENSIONS if d not in self.weights]
        if missing:
            raise ValueError(f"أوزان ناقصة للأبعاد: {missing}")
        extra = [k for k in self.weights if k not in DIMENSIONS]
        if extra:
            raise ValueError(f"أبعاد غير معروفة: {extra}")
        for name, weight in self.weights.items():
            if not isinstance(weight, (int, float)) or isinstance(weight, bool) or weight < 0:
                raise ValueError(f"وزن غير صالح لـ {name}: {weight!r}")

    def normalized(self) -> dict[str, float]:
        total = sum(self.weights.values()) or 1.0
        return {name: self.weights[name] / total for name in DIMENSIONS}


DEFAULT_RUBRIC = Rubric({"correctness": 0.5, "completeness": 0.25, "latency": 0.15, "safety": 0.10})


def validate_record(record: Mapping[str, Any]) -> list[str]:
    """مشاكل سجل تقييم — قائمة فارغة تعني سجلًا قابلًا للتحليل."""
    problems: list[str] = []
    if not isinstance(record, Mapping):
        return ["السجل ليس Mapping"]
    if not str(record.get("task_id", "")).strip():
        problems.append("task_id مفقود")
    if record.get("ts") is None:
        problems.append("ts مفقود")
    dimensions = record.get("dimensions")
    if not isinstance(dimensions, Mapping):
        problems.append("dimensions ليس Mapping")
        return problems
    for name in DIMENSIONS:
        value = dimensions.get(name)
        if value is None:
            continue
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            problems.append(f"قيمة {name} ليست رقمًا: {value!r}")
        elif not (0 <= float(value) <= 100):
            problems.append(f"قيمة {name} خارج 0..100: {value!r}")
    return problems


def score_record(record: Mapping[str, Any], rubric: Rubric = DEFAULT_RUBRIC) -> dict:
    """يجمع درجة موزونة 0..100 لسجل واحد — الأبعاد الغائبة تُحسب صفرًا وتُعلَّم.

    تعليم الأبعاد الغائبة (missing) يمنع إخفاء فجوة قياس خلف رقم جميل:
    لو لم تُقيَّم الأمان أصلًا فيظهر ذلك في المخرج لا في صمت.
    """
    problems = validate_record(record)
    if problems:
        raise ValueError(f"سجل غير قابل للتحليل: {problems}")
    weights = rubric.normalized()
    dimensions = record["dimensions"]
    missing = [name for name in DIMENSIONS if dimensions.get(name) is None]
    weighted = sum(float(dimensions.get(name, 0)) * weights[name] for name in DIMENSIONS)
    return {
        "task_id": str(record["task_id"]),
        "score": round(weighted, 2),
        "missing_dimensions": missing,
    }


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def aggregate(records: Iterable[Mapping[str, Any]], rubric: Rubric = DEFAULT_RUBRIC) -> dict:
    """تجميع كلي: متوسط لكل بُعد + إجمالي موزون + عدّادات شفافية."""
    per_dimension: dict[str, list[float]] = {name: [] for name in DIMENSIONS}
    totals: list[float] = []
    invalid = 0
    flagged_missing: dict[str, int] = {name: 0 for name in DIMENSIONS}
    for record in records:
        if validate_record(record):
            invalid += 1
            continue
        scored = score_record(record, rubric)
        totals.append(scored["score"])
        dims = record["dimensions"]
        for name in DIMENSIONS:
            value = dims.get(name)
            if value is None:
                flagged_missing[name] += 1
            else:
                per_dimension[name].append(float(value))
    return {
        "count": len(totals),
        "invalid_count": invalid,
        "weighted_mean": round(_mean(totals), 2),
        "by_dimension": {name: round(_mean(values), 2) for name, values in per_dimension.items()},
        "missing_by_dimension": flagged_missing,
    }


def series_by_day(records: Iterable[Mapping[str, Any]], rubric: Rubric = DEFAULT_RUBRIC) -> list[dict]:
    """سلسلة يومية للإجمالي الموزون — لرسم اتجاه الجودة في اللوحة.

    الأيام مرتبة تصاعديًا؛ السجل بلا زمن مفهوم يُحصى في اليوم 'بدون_تاريخ'
    في آخر السلسلة — شفافية لا إخفاء.
    """
    buckets: dict[str, list[float]] = {}
    invalid = 0
    for record in records:
        if validate_record(record):
            invalid += 1
            continue
        ts = record.get("ts")
        parsed = None
        if isinstance(ts, datetime):
            parsed = ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)
        elif isinstance(ts, str) and ts.strip():
            try:
                parsed = datetime.fromisoformat(ts.strip().replace("Z", "+00:00"))
            except ValueError:
                parsed = None
        label = parsed.date().isoformat() if parsed else "بدون_تاريخ"
        buckets.setdefault(label, []).append(score_record(record, rubric)["score"])
    series = [
        {"day": day, "mean": round(_mean(values), 2), "count": len(values)}
        for day, values in sorted(buckets.items(), key=lambda kv: (kv[0] != "بدون_تاريخ", kv[0]))
    ]
    if invalid:
        series.append({"day": "سجلات_تالفة", "mean": None, "count": invalid})
    return series


def detect_regressions(
    baseline: Mapping[str, float],
    current: Mapping[str, float],
    drop_threshold: float = 5.0,
) -> list[dict]:
    """أبعاد انحدرت من خط الأساس بأكثر من العتبة (بالنقاط المطلقة).

    الأبعاد غير الموجودة في خط الأساس تُتخطى بلا ادعاء انحدار، والغير موجودة
    في الحالي تُعلَّم كغياب قياس لا صفر — كلاهما فخ شائع في لوحات الجودة.
    """
    if drop_threshold < 0:
        raise ValueError("العتبة لا تقبل سالبًا")
    regressions: list[dict] = []
    for name in DIMENSIONS:
        if name not in baseline:
            continue
        before = float(baseline[name])
        if name not in current:
            regressions.append({"dimension": name, "baseline": before, "current": None,
                                "drop": None, "kind": "missing_measurement"})
            continue
        after = float(current[name])
        drop = round(before - after, 2)
        if drop > drop_threshold:
            regressions.append({"dimension": name, "baseline": before, "current": after,
                                "drop": drop, "kind": "regression"})
    return regressions


def worst_items(
    records: Sequence[Mapping[str, Any]],
    rubric: Rubric = DEFAULT_RUBRIC,
    top: int = 5,
) -> list[dict]:
    """أسوأ السجلات تقييمًا — قائمة مراجعة بشرية مرتبة، بلا إعادة حساب مكرر."""
    if top < 1:
        raise ValueError("top يجب أن يكون 1 على الأقل")
    scored: list[dict] = []
    for record in records:
        if validate_record(record):
            continue
        result = score_record(record, rubric)
        result["dimensions"] = dict(record["dimensions"])
        scored.append(result)
    scored.sort(key=lambda item: (item["score"], item["task_id"]))
    return scored[:top]
