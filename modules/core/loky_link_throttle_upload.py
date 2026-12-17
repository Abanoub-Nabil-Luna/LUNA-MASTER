# -*- coding: utf-8 -*-
"""تنظيم سرعة رفع المرفقات (عادل ومحصور).

توزيع ميزانية بايت/ثانية على النوافذ: كل نافذة (ثانية) تسمح
بحد أقصى، وتراكم غير مستخدم لا يتجاوز سقف انفجار صغير.
قرار محلي صرف — لا نوم ولا خيوط هنا.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class _Window:
    start: float
    used: int = 0


class UploadThrottle:
    """محدد سرعة رفع بنافذة ثانية وسقف انفجار."""

    def __init__(self, bytes_per_second: int, burst_bytes: int = 0) -> None:
        if bytes_per_second <= 0:
            raise ValueError("السرعة يجب أن تكون موجبة")
        if burst_bytes < 0:
            raise ValueError("سقف الانفجار سالب")
        self._rate = bytes_per_second
        self._burst = burst_bytes
        self._window: _Window | None = None
        self._carry = 0  # رصيد غير مستخدم من النوافذ السابقة

    def allow(self, now: float, requested: int) -> tuple[bool, int]:
        """قرار رفع requested بايت الآن: (مسموح، المسموح منه)."""
        if requested < 0:
            raise ValueError("مطلوب سالب")
        if self._window is None or now >= self._window.start + 1.0:
            # نافذة جديدة: الرصيد يُحمل بسقف الانفجار
            if self._window is not None:
                leftover = self._rate - self._window.used
                self._carry = min(self._carry + leftover, self._burst)
            self._window = _Window(start=float(int(now)))
        budget = self._rate + self._carry - self._window.used
        if budget <= 0:
            return False, 0
        granted = min(requested, budget)
        self._window.used += granted
        self._carry -= max(0, granted - self._rate)
        return True, granted

    def rate(self) -> int:
        return self._rate

    def effective_remaining(self) -> int:
        if self._window is None:
            return self._rate
        return max(0, self._rate - self._window.used)
