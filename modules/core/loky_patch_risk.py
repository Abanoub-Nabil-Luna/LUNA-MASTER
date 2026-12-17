# -*- coding: utf-8 -*-
"""تقييم مخاطر الرقع (النظام 1b) — درجة مخاطرة ثابتة قبل تطبيق رقعة.

قبل أن يطبق الوكيل رقعة على ملفات النظام، يجب تقدير خطورتها بقواعد
معلنة: ملف حساس، حجم التغيير، ملفات اختبار مفقودة، إزالة حماية.
هذه الوحدة تحسب درجة 0-100 مع أسباب، حتمية وبلا I/O.

العقد:
- رقعة: {files: [{path, lines_added, lines_removed, deleted}], touches_tests: bool}.
- أوزان: حساسية المسار (40)، الحجم (30)، غياب اختبار (20)، حذف حماية (10).
- الحساسية: paths محجوزة (core/, auth/, secrets, migration) ترفع الدرجة.
- الحكم: <25 منخفض، <55 متوسط، وإلا عالٍ — الحدود شاملة الأطراف يمينًا.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

__all__ = ["PatchRiskError", "PatchRisk", "assess_patch", "SENSITIVE_MARKERS"]

SENSITIVE_MARKERS = ("core/", "auth/", "secrets", "migration", "permission")
TEST_MARKERS = ("tests/", "test_")


class PatchRiskError(ValueError):
    """رقعة غير قابلة للتقييم — رسائل عربية صريحة."""


@dataclass(frozen=True)
class PatchRisk:
    """تقييم رقعة: الدرجة + الأسباب مرتبة بالوزن التنازلي."""

    score: int
    level: str
    reasons: tuple

    def to_dict(self) -> dict:
        return {"score": self.score, "level": self.level, "reasons": list(self.reasons)}


def _level(score: int) -> str:
    if score < 25:
        return "منخفض"
    if score < 55:
        return "متوسط"
    return "عالٍ"


def _is_sensitive(path: str) -> bool:
    lowered = path.lower().replace("\\", "/")
    return any(marker in lowered for marker in SENSITIVE_MARKERS)


def _looks_like_test(path: str) -> bool:
    lowered = path.lower().replace("\\", "/")
    return any(marker in lowered for marker in TEST_MARKERS)


def assess_patch(files: Iterable, touches_tests: bool = False) -> PatchRisk:
    """يقيّم رقعة كاملة — الأسباب بترتيب الوزن، والدرجة سقفها 100."""
    file_list = list(files)
    if not file_list:
        raise PatchRiskError("رقعة بلا ملفات لا تُقيَّم")
    reasons: list = []
    score = 0

    sensitive_paths = [str(f.get("path", "")) for f in file_list
                       if isinstance(f, Mapping) and _is_sensitive(str(f.get("path", "")))]
    if sensitive_paths:
        score += 40
        reasons.append(f"ملفات حساسة: {', '.join(sorted(set(sensitive_paths)))}")

    churn = 0
    deleted = 0
    for item in file_list:
        if not isinstance(item, Mapping):
            raise PatchRiskError("عنصر ملف ليس خريطة")
        added = item.get("lines_added", 0)
        removed = item.get("lines_removed", 0)
        for value in (added, removed):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise PatchRiskError(f"عدد أسطر غير صالح: {value!r}")
        churn += added + removed
        if item.get("deleted"):
            deleted += 1
    if churn > 400:
        score += 30
        reasons.append(f"حجم التغيير كبير: {churn} سطرًا")
    elif churn > 150:
        score += 18
        reasons.append(f"حجم التغيير متوسط: {churn} سطرًا")

    non_test_files = [str(item.get("path", "")) for item in file_list
                      if isinstance(item, Mapping) and not _looks_like_test(str(item.get("path", "")))]
    if non_test_files and not touches_tests:
        score += 20
        reasons.append("لا اختبارات مصاحبة للرقعة")

    if deleted:
        score += 10
        reasons.append(f"الرقعة تحذف {deleted} ملفًا")

    score = min(100, score)
    return PatchRisk(score=score, level=_level(score), reasons=tuple(reasons))
