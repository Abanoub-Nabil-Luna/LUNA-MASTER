# -*- coding: utf-8 -*-
"""بوابة البطارية: حدود المزامنة بحسب حالة الطاقة.

المبدأ من سجل التدقيق: «مزامنة خلفية محدودة بالبطارية».
القرار محلي صرف: يعطي سقف عمل (بنود/مرفقات) بحسب مستوى
الشحن وما إذا كان الجهاز على الشاحن أو في وضع التوفير.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

LOW_BATTERY_PERCENT = 20
MID_BATTERY_PERCENT = 50


class PowerMode(Enum):
    CHARGING = "على الشاحن"
    FULL = "طاقة جيدة"
    MID = "طاقة متوسطة"
    LOW = "بطارية منخفضة"
    SAVER = "وضع التوفير"


@dataclass(frozen=True)
class PowerReport:
    """تقرير طاقة الجهاز: نسبة، شاحن، وضع توفير."""

    battery_percent: int
    charging: bool
    saver_on: bool

    def validate(self) -> None:
        if not 0 <= self.battery_percent <= 100:
            raise ValueError("نسبة البطارية خارج النطاق")


class BatteryGate:
    """بوابة: سقف بنود المزامنة بحسب الطاقة."""

    def __init__(
        self,
        full_budget: int = 500,
        mid_budget: int = 200,
        low_budget: int = 50,
    ) -> None:
        if min(full_budget, mid_budget, low_budget) < 0:
            raise ValueError("ميزانية سالبة")
        self._budgets = {
            PowerMode.CHARGING: full_budget,
            PowerMode.FULL: full_budget,
            PowerMode.MID: mid_budget,
            PowerMode.LOW: low_budget,
            PowerMode.SAVER: low_budget,
        }

    def mode_for(self, report: PowerReport) -> PowerMode:
        report.validate()
        if report.saver_on:
            return PowerMode.SAVER
        if report.charging:
            return PowerMode.CHARGING
        if report.battery_percent <= LOW_BATTERY_PERCENT:
            return PowerMode.LOW
        if report.battery_percent <= MID_BATTERY_PERCENT:
            return PowerMode.MID
        return PowerMode.FULL

    def budget_for(self, report: PowerReport) -> int:
        return self._budgets[self.mode_for(report)]

    def allow_sync(self, report: PowerReport, items: int) -> tuple[bool, int]:
        """هل تُنفَّذ دفعة بحجم items؟ يعيد (مسموح، الحد المسموح منه)."""
        budget = self.budget_for(report)
        if items <= 0:
            return False, 0
        if items <= budget:
            return True, items
        return (budget > 0), budget


class BackoffPlan:
    """خطة تعويض بطيء بعد فشل متكرر: فاصل يتناسب أسيًا بسقف."""

    def __init__(self, base_seconds: int = 30, max_seconds: int = 1800) -> None:
        if base_seconds <= 0 or max_seconds < base_seconds:
            raise ValueError("قيم خطة غير صالحة")
        self._base = base_seconds
        self._max = max_seconds

    def delay_for(self, consecutive_failures: int) -> int:
        """فاصل المحاولة القادمة بعد n فشل متتالٍ."""
        if consecutive_failures <= 0:
            return 0
        delay = self._base * (2 ** min(consecutive_failures - 1, 10))
        return min(delay, self._max)

    def reset_after_success(self) -> int:
        return 0
