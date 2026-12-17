# -*- coding: utf-8 -*-
"""مقدّر التقدم (S-ADJ) — نسبة إنجاز ووقت متبقٍ من عدّادات مرّرة.

العمليات الطويلة تحتاج شريط تقدم صادقًا؛ هذا المقدّر يحسب النسبة
من (المنجز/الإجمالي) والوقت المتبقي من متوسط السرعة المرّرة —
بلا ساعة داخلية وبلا تخمين، والتقديرات المبكرة تُعلن «غير موثوق».

العقد:
- النسبة: done/total — total صفر ⇒ خطأ؛ النتيجة 0..1 بخانتين.
- الوقت المتبقي: يحتاج elapsed_seconds مرّرًا؛ أقل من 5 ثوانٍ ⇒ غير موثوق.
- التراجع (نسبة أقل من السابقة) يُعلن regression — لا يُخفى.
- القيم السالبة ⇒ خطأ صريح.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["ProgressError", "ProgressReport", "compute_progress", "RELIABLE_AFTER_SECONDS"]

RELIABLE_AFTER_SECONDS = 5


class ProgressError(ValueError):
    """تقدم غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class ProgressReport:
    """تقرير تقدم: نسبة + متبقٍ + موثوقية."""

    ratio: float
    done: int
    total: int
    remaining_seconds: float
    reliable: bool
    regression: bool

    def to_dict(self) -> "dict":
        return {"ratio": self.ratio, "done": self.done, "total": self.total,
                "remaining_seconds": self.remaining_seconds,
                "reliable": self.reliable, "regression": self.regression}


def compute_progress(
    done: object,
    total: object,
    elapsed_seconds: object = 0,
    previous_ratio: object = None,
) -> ProgressReport:
    """يحسب تقرير تقدم — الحدود صارمة والسرعة من المرّر."""
    if not isinstance(done, int) or isinstance(done, bool) or done < 0:
        raise ProgressError(f"المنجز عدد غير سالب: {done!r}")
    if not isinstance(total, int) or isinstance(total, bool) or total <= 0:
        raise ProgressError(f"الإجمالي عدد موجب: {total!r}")
    if done > total:
        raise ProgressError(f"المنجز يتجاوز الإجمالي: {done} > {total}")
    if not isinstance(elapsed_seconds, (int, float)) or isinstance(elapsed_seconds, bool) or elapsed_seconds < 0:
        raise ProgressError(f"الزمن المنقضي غير سالب: {elapsed_seconds!r}")
    ratio = round(done / total, 2)
    regression = False
    if previous_ratio is not None:
        if not isinstance(previous_ratio, (int, float)) or isinstance(previous_ratio, bool):
            raise ProgressError(f"النسبة السابقة رقم: {previous_ratio!r}")
        if not (0.0 <= float(previous_ratio) <= 1.0):
            raise ProgressError(f"النسبة السابقة خارج [0,1]: {previous_ratio!r}")
        regression = float(ratio) < float(previous_ratio)
    if elapsed_seconds < RELIABLE_AFTER_SECONDS or done == 0:
        remaining = -1.0
        reliable = False
    else:
        rate = done / elapsed_seconds
        remaining = round((total - done) / rate, 1)
        reliable = True
    if done == total:
        remaining = 0.0
        reliable = True
    return ProgressReport(ratio=ratio, done=done, total=total,
                          remaining_seconds=remaining, reliable=reliable,
                          regression=regression)


def aggregate_steps(percents: "list") -> float:
    """نسبة إجمالية من مراحل متعددة بأوزان متساوية — حتمية."""
    if not isinstance(percents, (list, tuple)) or not percents:
        raise ProgressError("مراحل فارغة لا تُجمع")
    for value in percents:
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not (0.0 <= float(value) <= 1.0):
            raise ProgressError(f"نسبة مرحلة خارج [0,1]: {value!r}")
    return round(sum(percents) / len(percents), 2)
