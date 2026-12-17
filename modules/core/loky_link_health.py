# -*- coding: utf-8 -*-
"""فحص صحة الخادم المحلي للرفيق.

فحوصات محلية صرف: نقطة نهاية تستجيب، مساحة تخزين، عمر
آخر مزامنة، عدّاد أخطاء. يبني ملخصًا نصيًا وكودًا (ok/degraded/down).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HealthInput:
    """مدخلات فحص: كلها من قياسات محلية."""

    endpoint_responds: bool
    free_bytes: int
    free_bytes_floor: int = 100 * 1024 * 1024
    last_sync_age_seconds: float | None = None
    sync_age_limit_seconds: float = 3600.0
    recent_errors: int = 0
    errors_limit: int = 10

    def validate(self) -> None:
        if self.free_bytes < 0:
            raise ValueError("مساحة سالبة")
        if self.recent_errors < 0:
            raise ValueError("عدّاد أخطاء سالب")


def health_code(h: HealthInput) -> str:
    """كود الحالة: ok / degraded / down.

    - down: النقطة لا تستجيب.
    - degraded: تستجيب لكن مؤشرات سيئة (مساحة، تأخر مزامنة، أخطاء).
    - ok: البقية.
    """
    h.validate()
    if not h.endpoint_responds:
        return "down"
    issues = 0
    if h.free_bytes < h.free_bytes_floor:
        issues += 1
    if h.last_sync_age_seconds is not None and h.last_sync_age_seconds > h.sync_age_limit_seconds:
        issues += 1
    if h.recent_errors >= h.errors_limit:
        issues += 1
    if issues > 0:
        return "degraded"
    return "ok"


def health_summary(h: HealthInput) -> list[str]:
    """أسطر ملخص عربية للعرض."""
    code = health_code(h)
    lines = ["الخادم المحلي: " + {"ok": "سليم", "degraded": "متدهور", "down": "متوقف"}[code]]
    if h.free_bytes < h.free_bytes_floor:
        lines.append("تنبيه: مساحة التخزين منخفضة")
    if h.last_sync_age_seconds is not None and h.last_sync_age_seconds > h.sync_age_limit_seconds:
        lines.append("تنبيه: تأخرت المزامنة")
    if h.recent_errors >= h.errors_limit:
        lines.append("تنبيه: أخطاء متكررة")
    return lines


class HealthHistory:
    """سجل أكواد فحص محصور: آخر N فحص بنوافذ زمنية."""

    def __init__(self, max_entries: int = 100) -> None:
        if max_entries <= 0:
            raise ValueError("سقف سجل غير صالح")
        self._max = max_entries
        self._entries: list[tuple[float, str]] = []

    def record(self, code: str, at: float) -> None:
        if code not in {"ok", "degraded", "down"}:
            raise ValueError("كود فحص غير معروف: " + code)
        self._entries.append((at, code))
        while len(self._entries) > self._max:
            self._entries.pop(0)

    def uptime_percent(self, since: float) -> int:
        """نسبة فحوصات ok منذ طابع معين."""
        window = [c for (t, c) in self._entries if t >= since]
        if not window:
            return 0
        return (sum(1 for c in window if c == "ok") * 100) // len(window)

    def last_code(self) -> str | None:
        return self._entries[-1][1] if self._entries else None

    def size(self) -> int:
        return len(self._entries)
