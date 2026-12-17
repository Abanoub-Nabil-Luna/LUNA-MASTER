# -*- coding: utf-8 -*-
"""تنبيهات امتلاء القرص المحلي: مراقبة النسبة المستعملة بمستويات
تحذير/حرج مع تقييد التكرار، وتقدير الأيام المتبقية من معدل النمو —
قراءة محلية فقط (127.0.0.1)، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class DiskAlert:
    level: str          # ok | warn | critical
    used_percent: int
    free_bytes: int
    days_left: Optional[int]
    message: str


class DiskAlertManager:
    """مدير تنبيهات القرص: مستويات + تقييد تكرار + تقدير المتبقي."""

    def __init__(self, warn_percent: int = 80, critical_percent: int = 92):
        if not (0 < warn_percent < critical_percent <= 100):
            raise ValueError("العتبات يجب أن تتزايد")
        self._warn = warn_percent
        self._critical = critical_percent
        self._last_level = "ok"

    def used_percent(self, total_bytes: int, free_bytes: int) -> int:
        if total_bytes <= 0:
            raise ValueError("الحجم الكلي موجب")
        if free_bytes < 0 or free_bytes > total_bytes:
            raise ValueError("المساحة الحرة غير منطقية")
        return round(100 * (total_bytes - free_bytes) / total_bytes)

    def days_left(self, free_bytes: int, growth_bytes_per_day: float) -> Optional[int]:
        """أيام متوقعة حتى الامتلاء بمعدل النمو اليومي؛ None إن لم ينمو."""
        if free_bytes < 0:
            raise ValueError("المساحة الحرة غير سالبة")
        if growth_bytes_per_day <= 0:
            return None
        return int(free_bytes / growth_bytes_per_day)

    def level_for(self, used_percent: int) -> str:
        if used_percent >= self._critical:
            return "critical"
        if used_percent >= self._warn:
            return "warn"
        return "ok"

    def evaluate(self, total_bytes: int, free_bytes: int,
                 growth_bytes_per_day: float = 0.0) -> DiskAlert:
        """تقييم الحالة وإصدار تنبيه فقط عند تغيّر المستوى."""
        pct = self.used_percent(total_bytes, free_bytes)
        level = self.level_for(pct)
        days = self.days_left(free_bytes, growth_bytes_per_day)
        escalated = level != self._last_level
        self._last_level = level
        msg = {
            "ok": "القرص بحالة سليمة",
            "warn": "تحذير: مساحة القرص تنخفض",
            "critical": "خطر: القرص شبه ممتلئ — نظّف المرفقات",
        }[level]
        if not escalated:
            msg = "(مكتوم) " + msg
        if level == "warn" and days is not None and days <= 14:
            msg += " — المتوقع الامتلاء خلال " + str(days) + " يومًا"
        return DiskAlert(level, pct, free_bytes, days, msg)

    def should_prompt_cleanup(self, alert: DiskAlert) -> bool:
        """عرض واجهة تنظيف المرفقات؟ فقط عند الحرج أو أسبوعين للمتبقي."""
        if alert.level == "critical":
            return True
        return alert.level == "warn" and alert.days_left is not None and alert.days_left <= 14
