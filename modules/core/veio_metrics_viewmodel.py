# -*- coding: utf-8 -*-
"""نموذج عرض القياسات والشواذ (الأنظمة 24/52) — حسابات لوحة خالصة.

سجل الأخطاء الموحد يحتاج عرضًا ذكيًا: معدلات نوافذ متدحرجة، شواذ
z-score، أعلى المكونات تسببًا، وحكم صحة أخضر/أصفر/أحمر بعتبات معلنة.
هذا النموذج العرضي كل ذلك بلا I/O — اللوحة تستهلك بنى جاهزة للعرض،
والحساب قابل للاختبار offscreen بالكامل.

العقد:
- المدخل أحداث خام {ts, level, component, message} أو سلاسل عدّ جاهزة.
- level المعروفة: error | warning | info؛ الغريب يُحصى unknown_level.
- z-score على سلال متساوية الطول: شاذ = |z| ≥ threshold؛ سلة واحدة
  أو انحراف معياري صفر لا تنتج شواذ مفتعلة — لا قسمة على صفر أبدًا.
- الحكم الصحي عتبات معلنة في HealthThresholds — بلا سحر خفي.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

from veio_event_query import bucket_by_interval, parse_ts

__all__ = [
    "LEVELS",
    "HealthThresholds",
    "DEFAULT_THRESHOLDS",
    "window_counts",
    "error_rate",
    "zscore_anomalies",
    "top_components",
    "health_status",
    "dashboard_rows",
]

LEVELS = ("error", "warning", "info")


@dataclass(frozen=True)
class HealthThresholds:
    """عتبات الحكم الصحي على معدل الأخطاء بالساعة — معلنة لا مضمّنة."""

    green_max: float = 5.0
    yellow_max: float = 20.0

    def __post_init__(self) -> None:
        if not (0 <= self.green_max <= self.yellow_max):
            raise ValueError("العتبات يجب أن تتدرج: أخضر ≤ أصفر")


DEFAULT_THRESHOLDS = HealthThresholds()


def _is_error_level(level: Any) -> bool:
    return isinstance(level, str) and level.strip().lower() == "error"


def window_counts(
    events: Iterable[Mapping],
    interval_minutes: int = 60,
) -> list[dict]:
    """عدّ الأخطاء في سلال زمنية ثابتة — استخدم نافذة الأحداث الموحدة."""
    series = bucket_by_interval(events, interval_minutes)
    return [row for row in series if row["bucket_epoch"] != "بدون_زمن"]


def error_rate(
    events: Iterable[Mapping],
    window_minutes: int = 60,
) -> float:
    """معدل الأخطاء في آخر نافذة (خطأ/ساعة مكافئة) — الصفر صفر لا استنتاج."""
    picked = [e for e in events if _is_error_level(e.get("level"))] if isinstance(events, list) else []
    if not picked:
        return 0.0
    times = [parse_ts(e.get("ts")) for e in picked]
    known = [t for t in times if t is not None]
    if not known:
        return 0.0
    span_minutes = max(1.0, window_minutes)
    return round(len(known) * 60.0 / span_minutes, 3)


def zscore_anomalies(counts: Sequence[int], threshold: float = 2.5) -> list[dict]:
    """سلال شاذة إحصائيًا بz-score — محايد عند قلة البيانات أو التشتت الصفري.

    لا ادعاء شذوذ من سلتين ولا من سلسلة مستوية: الحساب يحتاج متوسطًا
    وتشتتًا ذا معنى، وإلا يعيد قائمة فارغة بلا شواذ مفتعلة.
    """
    if threshold <= 0:
        raise ValueError("عتبة z يجب أن تكون موجبة")
    values = [float(c) for c in counts]
    n = len(values)
    if n < 3:
        return []
    mean = sum(values) / n
    variance = sum((v - mean) ** 2 for v in values) / n
    std = variance ** 0.5
    if std < 1e-9:
        return []
    out = []
    for index, value in enumerate(values):
        z = (value - mean) / std
        if abs(z) >= threshold:
            out.append({"index": index, "value": int(value), "z": round(z, 3),
                        "kind": "spike" if z > 0 else "dip"})
    return out


def top_components(
    events: Iterable[Mapping],
    limit: int = 5,
) -> list[dict]:
    """أعلى المكونات تسببًا في الأخطاء — مرتبة تنازليًا بلا ربطة عشوائية."""
    if limit < 1:
        raise ValueError("limit على الأقل 1")
    counts: dict[str, int] = {}
    for event in events:
        if not _is_error_level(event.get("level")):
            continue
        component = str(event.get("component", "")).strip() or "غير مسمى"
        counts[component] = counts.get(component, 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [{"component": name, "errors": count} for name, count in ordered[:limit]]


def health_status(
    events: Iterable[Mapping],
    window_minutes: int = 60,
    thresholds: HealthThresholds = DEFAULT_THRESHOLDS,
) -> dict:
    """حكم صحة اللوحة: أخضر/أصفر/أحمر من معدل الأخطاء مقابل العتبات."""
    rate = error_rate(events, window_minutes)
    if rate <= thresholds.green_max:
        status, reason = "green", "المعدل داخل الحد الأخضر"
    elif rate <= thresholds.yellow_max:
        status, reason = "yellow", "المعدل في النطاق الأصفر — راقب"
    else:
        status, reason = "red", "المعدل تجاوز الأحمر — تدخل مطلوب"
    return {"status": status, "error_rate": rate, "window_minutes": window_minutes,
            "reason": reason}


def dashboard_rows(
    events: Iterable[Mapping],
    interval_minutes: int = 60,
    anomaly_threshold: float = 2.5,
) -> dict:
    """بنية لوحة كاملة في استدعاء واحد — ما تعرضه الواجهة بالحرف."""
    events = list(events)
    levels: dict[str, int] = {level: 0 for level in LEVELS}
    unknown = 0
    for event in events:
        level = str(event.get("level", "")).strip().lower()
        if level in levels:
            levels[level] += 1
        else:
            unknown += 1
    error_series = bucket_by_interval(
        [e for e in events if _is_error_level(e.get("level"))], interval_minutes)
    numeric_counts = [row["count"] for row in error_series if row["bucket_epoch"] != "بدون_زمن"]
    return {
        "totals": {**levels, "unknown_level": unknown},
        "series": error_series,
        "anomalies": zscore_anomalies(numeric_counts, anomaly_threshold),
        "top_components": top_components(events),
        "health": health_status(events, interval_minutes),
    }
