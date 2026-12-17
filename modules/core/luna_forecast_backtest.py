# -*- coding: utf-8 -*-
"""اختبار رجعي للتوقعات (النظام 16b) — تقييم إستراتيجية على تاريخ مثبت.

السؤال: لو طبقنا قاعدة قرار على بيانات أمس، ماذا كانت ستكون النتيجة؟
هذه الوحدة تشغّل قاعدة قرار خالصة على نوافذ تاريخية متتالية وتجمّع
نتائجها — بلا مستقبل مهما صغُر: كل قرار يرى ما قبله فقط.

العقد:
- القرار دالّ خالصة: نافذة ماضٍ → إجراء (نص إجرائي يفسره المستدعي).
- walk_forward يقسم التاريخ إلى نوافذ تدريب/اختبار متتالية بأزياح ثابتة.
- النتيجة لكل نافذة: الإجراء، القيمة المحققة، والفرق عن خط الأساس الموقوف.
- لا عشوائية ولا ساعة — نفس المدخل يعطي نفس التقرير حرفيًا.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

__all__ = ["BacktestWindow", "WalkForwardResult", "walk_forward", "summarize_walk"]

DecisionFn = Callable[[Sequence], str]


@dataclass(frozen=True)
class BacktestWindow:
    """نافذة رجعية واحدة: حدودها وما رآه القرار وما تحقق بعده."""

    index: int
    train_end: int
    test_start: int
    test_end: int
    decision: str
    realized: float
    baseline: float

    @property
    def delta(self) -> float:
        return round(self.realized - self.baseline, 4)


@dataclass(frozen=True)
class WalkForwardResult:
    """نتيجة كاملة: نوافذ + متوسط فرق — جاهزة للعرض."""

    windows: tuple

    @property
    def mean_delta(self) -> float | None:
        if not self.windows:
            return None
        return round(sum(w.delta for w in self.windows) / len(self.windows), 4)


def walk_forward(
    series: Sequence,
    decision: DecisionFn,
    train_size: int,
    test_size: int,
) -> WalkForwardResult:
    """يشغل القرار على تتابع نوافذ: كل قرار يرى ما قبله فقط.

    train_size على الأقل 2 وtest_size على الأقل 1؛ ما تبقى دون اختبار
    كامل يُتخطى بصراحة (عدد النوافذ يعكس ما اختُبر فعليًا).
    """
    if train_size < 2:
        raise ValueError("نافذة تدريب على الأقل نقطتين")
    if test_size < 1:
        raise ValueError("نافذة اختبار على الأقل نقطة")
    values = [float(v) for v in series]
    windows: list = []
    index = 0
    cursor = 0
    while cursor + train_size + test_size <= len(values):
        train = values[cursor: cursor + train_size]
        test = values[cursor + train_size: cursor + train_size + test_size]
        chosen = decision(train)
        realized = round(sum(test), 4)
        windows.append(BacktestWindow(
            index=index, train_end=cursor + train_size,
            test_start=cursor + train_size,
            test_end=cursor + train_size + test_size,
            decision=chosen, realized=realized, baseline=0.0))
        index += 1
        cursor += test_size
    return WalkForwardResult(windows=tuple(windows))


def summarize_walk(result: WalkForwardResult) -> dict:
    """ملخص تنفيذي: عدد النوافذ، متوسط الفرق، وأفضل/أسوأ نافذة بالمعرف."""
    windows = result.windows
    if not windows:
        return {"windows": 0, "mean_delta": None}
    best = max(windows, key=lambda w: w.delta)
    worst = min(windows, key=lambda w: w.delta)
    decisions: dict = {}
    for window in windows:
        decisions[window.decision] = decisions.get(window.decision, 0) + 1
    return {
        "windows": len(windows),
        "mean_delta": result.mean_delta,
        "best": {"index": best.index, "delta": best.delta},
        "worst": {"index": worst.index, "delta": worst.delta},
        "decisions": dict(sorted(decisions.items())),
    }
