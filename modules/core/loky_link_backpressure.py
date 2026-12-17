# -*- coding: utf-8 -*-
"""ضغط عكسي (backpressure) عند امتلاء طوابير الخادم.

مستويات ضغط (أخضر/أصفر/أحمر) بحسب نسبة الامتلاء، وقرارات
(اقبل/أرجئ/ارفض) بحسب المستوى وأولوية الطلب، وتصريف تدريجي
عند التفريغ. بلا خيوط — حالة تُفحص.
"""

from __future__ import annotations

from dataclasses import dataclass

YELLOW_AT = 0.6
RED_AT = 0.9


@dataclass(frozen=True)
class PressureLevel:
    """مستوى الضغط: نسبة، اسم عربي، قرار افتراضي."""

    ratio: float
    name: str   # أخضر/أصفر/أحمر
    default_decision: str  # accept / defer / reject


class BackpressureGate:
    """بوابة ضغط لطابور بسعة: قرار دخول بحسب الامتلاء والأولوية."""

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("سعة غير صالحة")
        self._capacity = capacity
        self._size = 0

    def ratio(self) -> float:
        return self._size / self._capacity

    def level(self) -> PressureLevel:
        r = self.ratio()
        if r >= RED_AT:
            return PressureLevel(r, "أحمر", "reject")
        if r >= YELLOW_AT:
            return PressureLevel(r, "أصفر", "defer")
        return PressureLevel(r, "أخضر", "accept")

    def admit(self, priority: int) -> tuple[str, str]:
        """قرار طلب بأولوية (0=أعلى): (قرار، سبب عربي)."""
        if not 0 <= priority <= 9:
            raise ValueError("أولوية خارج النطاق")
        lvl = self.level()
        if priority == 0:
            # الأعلى أولوية يُقبل حتى الأحمر ما لم يمتلئ تمامًا
            if self._size < self._capacity:
                self._size += 1
                return "accept", "أولوية عليا"
            return "reject", "الطابور ممتلئ تمامًا"
        if lvl.name == "أخضر":
            self._size += 1
            return "accept", "طابور مريح"
        if lvl.name == "أصفر":
            if priority <= 4:
                self._size += 1
                return "accept", "أولوية كافية عند الضغط الأصفر"
            return "defer", "ضغط أصفر: أجّل الإرسال"
        # أحمر
        return "defer" if priority <= 2 else "reject", "ضغط أحمر"

    def release(self, n: int = 1) -> int:
        """تفريغ عناصر: يعيد الحجم بعد التفريغ."""
        if n < 0:
            raise ValueError("تفريغ سالب")
        self._size = max(0, self._size - n)
        return self._size

    def size(self) -> int:
        return self._size
