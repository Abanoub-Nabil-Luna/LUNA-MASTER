# -*- coding: utf-8 -*-
"""حالة المزودين على مستوى العرض (النظام 26b) — دفتر صحة خالص.

لوحة الموجه تحتاج صفوفًا جاهزة: صحة كل مزود، آخر خطأ 401/403، فتوات
التبريد، ونسب النجاح من تاريخ المحاولات. هذه الوحدة تملك ذلك الدفتر
خالصًا — الشبكة الفعلية في loky_providers والموجّه في lok_routing_policy.

العقد:
- تسجيل محاولة: success أو failure(status) — الأعطال غير 401/403 لا
  تُبرّد لكنها تُحتسب في نسبة النجاح وآخر خطأ.
- نسبة النجاح من آخر N محاولات فقط (نافذة) — التاريخ القديم لا يخفي عطلًا.
- الصحة: healthy | degraded | cooling | disabled — بأسباب نصية.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Sequence

__all__ = ["ProviderRecord", "ProviderStatusBook", "COOLING_STATUSES"]

COOLING_STATUSES = (401, 403)


@dataclass
class ProviderRecord:
    """سجل مزود: عدّادات نافذة + آخر أخطاء + حالة يدوية."""

    provider: str
    attempts: list[bool] = field(default_factory=list)
    last_error: str = ""
    last_error_at: float | None = None
    cooldown_until: float = 0.0
    manual_disabled: bool = False

    @property
    def success_rate(self) -> float:
        if not self.attempts:
            return 1.0
        return round(sum(1 for ok in self.attempts if ok) / len(self.attempts), 3)


class ProviderStatusBook:
    """دفتر حالة المزودين — نافذة منزلقة بحجم ثابت لكل مزود."""

    def __init__(self, window_size: int = 20, degraded_below: float = 0.5,
                 cooldown_seconds: float = 300.0) -> None:
        if window_size < 1:
            raise ValueError("نافذة على الأقل محاولة واحدة")
        if not (0.0 <= degraded_below <= 1.0):
            raise ValueError("عتبة التدهور بين 0 و1")
        if cooldown_seconds <= 0:
            raise ValueError("تبريد غير موجب")
        self._window = window_size
        self._degraded_below = degraded_below
        self._cooldown = cooldown_seconds
        self._records: dict[str, ProviderRecord] = {}

    def record(self, provider: str) -> ProviderRecord:
        provider = str(provider).strip()
        if not provider:
            raise ValueError("اسم مزود مطلوب")
        return self._records.setdefault(provider, ProviderRecord(provider=provider))

    def record_attempt(self, provider: str, ok: bool, now: float,
                       status: int | None = None) -> dict:
        """يسجل محاولة واحدة — يعيد ملخصًا فوريًا يعرضه الموجّه."""
        entry = self.record(provider)
        entry.attempts.append(bool(ok))
        del entry.attempts[:-self._window]
        if not ok:
            entry.last_error = f"failure:{status}" if status else "failure:unknown"
            entry.last_error_at = float(now)
            if status in COOLING_STATUSES:
                entry.cooldown_until = max(entry.cooldown_until, float(now) + self._cooldown)
        return self.row(provider, now)

    def disable(self, provider: str) -> None:
        """تعطيل يدوي موثق — قرار المالك لا استنتاج آلي."""
        self.record(provider).manual_disabled = True

    def enable(self, provider: str) -> None:
        self.record(provider).manual_disabled = False

    def row(self, provider: str, now: float = 0.0) -> dict:
        """صف عرض واحد: صحة + نسبة + آخر خطأ + متبقي التبريد."""
        entry = self.record(provider)
        cooling = entry.cooldown_until > float(now)
        if entry.manual_disabled:
            health, reason = "disabled", "معطل يدويًا"
        elif cooling:
            health, reason = "cooling", "تبريد بعد فشل اعتماد"
        elif entry.attempts and entry.success_rate < self._degraded_below:
            health, reason = "degraded", "نسبة نجاح تحت العتبة"
        elif entry.attempts and entry.success_rate < 1.0:
            health, reason = "healthy", "نجاح مع أعطال محتملة"
        else:
            health, reason = "healthy", "لا أعطال مسجلة"
        return {
            "provider": entry.provider,
            "health": health,
            "reason": reason,
            "success_rate": entry.success_rate,
            "attempts_in_window": len(entry.attempts),
            "last_error": entry.last_error,
            "cooldown_remaining": round(max(0.0, entry.cooldown_until - float(now)), 1),
        }

    def rows(self, now: float = 0.0) -> list[dict]:
        return [self.row(provider, now) for provider in sorted(self._records)]

    def available(self, providers: Sequence[str], now: float) -> list[str]:
        """المتاحون للتنفيذ: غير المعطلين وغير المبرَّدين — ترتيب المدخل محفوظ."""
        out = []
        for provider in providers:
            entry = self._records.get(str(provider))
            if entry is None:
                out.append(str(provider))
                continue
            if entry.manual_disabled or entry.cooldown_until > float(now):
                continue
            out.append(str(provider))
        return out
