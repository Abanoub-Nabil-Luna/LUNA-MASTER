# -*- coding: utf-8 -*-
"""علامة تقدم مزامنة (watermark) لكل جهاز.

أعلى تسلسل مُعالَج لكل جهاز: لا إعادة معالجة لتسلسل أقدم،
وثبات عند قيم رجعية (ترفض)، وقراءة آمنة للاستئناف.
"""

from __future__ import annotations

from dataclasses import dataclass

_MAX_DEVICES = 32


@dataclass(frozen=True)
class WatermarkState:
    """حالة علامة: جهاز، أعلى تسلسل، آخر تحديث."""

    device_id: str
    last_seq: int
    updated_at: float


class SyncWatermark:
    """علامات تقدم لكل جهاز بسقف أجهزة."""

    def __init__(self, max_devices: int = _MAX_DEVICES) -> None:
        if max_devices <= 0:
            raise ValueError("سقف أجهزة غير صالح")
        self._max = max_devices
        self._marks: dict[str, WatermarkState] = {}

    def advance(self, device_id: str, seq: int, now: float) -> bool:
        """تقديم العلامة لتسلسل أعلى فقط. التسلسل الرجعي يُرفض."""
        if not device_id:
            raise ValueError("معرف جهاز فارغ")
        if seq < 0:
            raise ValueError("تسلسل سالب")
        cur = self._marks.get(device_id)
        if cur is not None and seq <= cur.last_seq:
            return False
        if cur is None and len(self._marks) >= self._max:
            oldest = min(self._marks, key=lambda k: self._marks[k].updated_at)
            del self._marks[oldest]
        self._marks[device_id] = WatermarkState(device_id, seq, now)
        return True

    def last_seq(self, device_id: str) -> int:
        m = self._marks.get(device_id)
        return m.last_seq if m else 0

    def should_process(self, device_id: str, seq: int) -> bool:
        """هل تسلسل جديد يجب معالجته؟ (أكبر من آخر علامة)"""
        return seq > self.last_seq(device_id)

    def state_of(self, device_id: str) -> WatermarkState | None:
        return self._marks.get(device_id)

    def devices(self) -> list[str]:
        return sorted(self._marks)

    def reset_device(self, device_id: str) -> bool:
        """تصفير علامة جهاز (إعادة مزامنة كاملة)."""
        return self._marks.pop(device_id, None) is not None
