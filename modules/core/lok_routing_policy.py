# -*- coding: utf-8 -*-
"""محرك سياسة توجيه النماذج (النظام 26) — قرارات خالصة فوق lok_model_router.

الموجّه الحي يستدعي المزودين؛ هذه الوحدة تملك *السياسة*: قواعد اختيار
بسقوف كلفة وأهداف زمن وسلاسل بديلة، ومصدر حقيقة لحالات 401/403
(تبريد لكل مزود بدل إعادة المحاولة الأعمى)، وحساب التوازن بين البدائل.

العقد:
- لا شبكة ولا ساعة: كل القرارات دوالّ خالصة على بيانات مرّت إليها.
- سياسة موجهة بقواعد مرتبة: أول قاعدة تقبل مرشحًا تفوز — الترتيب موثق.
- تبريد المزود (cooldown) منطقي بزمن نهاية يمرر المتصل؛ المجدول الحي
  يقارن به مع ساعته هو، وهنا لا ساعة إطلاقًا.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

__all__ = [
    "Candidate",
    "RoutingRule",
    "RoutingDecision",
    "ProviderCooldownBook",
    "evaluate_candidates",
    "pick_provider",
]

FAILURE_STATUSES = (401, 403)


@dataclass(frozen=True)
class Candidate:
    """مرشح تنفيذ: مزود بنموذج وكلفة متوقعة وزمن متوقع."""

    provider: str
    model: str
    expected_cost_cents: float = 0.0
    expected_latency_ms: int = 0
    healthy: bool = True


@dataclass(frozen=True)
class RoutingRule:
    """قاعدة توجيه: شروط قبول + إجراء (استخدم/استبعد) — الترتيب يفصل المتساويين."""

    name: str
    max_cost_cents: float | None = None
    max_latency_ms: int | None = None
    required_provider: str | None = None
    action: str = "use"      # use | reject
    reason: str = ""

    def __post_init__(self) -> None:
        if self.action not in ("use", "reject"):
            raise ValueError(f"إجراء غير معروف: {self.action}")
        if self.max_cost_cents is not None and self.max_cost_cents < 0:
            raise ValueError("سقف كلفة سالب")
        if self.max_latency_ms is not None and self.max_latency_ms < 0:
            raise ValueError("هدف زمني سالب")


@dataclass(frozen=True)
class RoutingDecision:
    """قرار موجه: مرشح مختار أو مرفوض — دائمًا مع سبب قابل للعرض."""

    chosen: Candidate | None
    reason: str
    rejected: tuple[tuple[str, str], ...] = ()   # (provider, سبب)

    @property
    def ok(self) -> bool:
        return self.chosen is not None


def evaluate_candidates(
    candidate: Candidate,
    rules: Sequence[RoutingRule],
) -> tuple[bool, str]:
    """يقيس مرشحًا على القواعد بالترتيب — أول رفض يقطع، وأول قبول صريح يثبت.

    قاعدة use بلا شروط تعني "مقبول افتراضيًا"، وقاعدة reject بلا شروط
    تعني "مرفوض دومًا" — كلاهما مسموح وموثق بالاسم والسبب.
    """
    for rule in rules:
        if rule.required_provider is not None and candidate.provider != rule.required_provider:
            continue
        if rule.max_cost_cents is not None and candidate.expected_cost_cents > rule.max_cost_cents:
            if rule.action == "reject":
                return False, rule.reason or f"تجاوز سقف الكلفة في قاعدة {rule.name}"
            continue
        if rule.max_latency_ms is not None and candidate.expected_latency_ms > rule.max_latency_ms:
            if rule.action == "reject":
                return False, rule.reason or f"تجاوز الهدف الزمني في قاعدة {rule.name}"
            continue
        if rule.action == "use":
            return True, rule.reason or f"مقبول بقاعدة {rule.name}"
    return True, "لا قواعد رفض تخصه — مقبول افتراضيًا"


class ProviderCooldownBook:
    """دفتر تبريد المزودين بعد 401/403 — بديل منطقي لإعادة المحاولة الأعمى."""

    def __init__(self, default_cooldown_seconds: float = 300.0) -> None:
        if default_cooldown_seconds <= 0:
            raise ValueError("تبريد افتراضي غير موجب")
        self._default = float(default_cooldown_seconds)
        self._until: dict[str, float] = {}
        self._history: dict[str, list[dict]] = {}

    def record_failure(self, provider: str, status: int, now: float,
                       cooldown_seconds: float | None = None) -> float:
        """يسجل فشل 401/403 ويعيد زمن نهاية التبريد — غير تلك الحالات يُرفض."""
        if status not in FAILURE_STATUSES:
            raise ValueError(f"التبريد لفشل الاعتماد فقط: {status}")
        provider = str(provider).strip()
        if not provider:
            raise ValueError("اسم مزود مطلوب")
        duration = float(cooldown_seconds) if cooldown_seconds else self._default
        until = float(now) + duration
        self._until[provider] = max(self._until.get(provider, 0.0), until)
        self._history.setdefault(provider, []).append(
            {"status": status, "at": float(now), "cooldown_until": until})
        return until

    def is_cooled(self, provider: str, now: float) -> bool:
        until = self._until.get(provider)
        return bool(until is not None and until > float(now))

    def available_providers(self, providers: Sequence[str], now: float) -> list[str]:
        return [p for p in providers if not self.is_cooled(p, now)]

    def clear(self, provider: str) -> None:
        """تخليص يدوي موثق (بعد تدوير مفاتيح مثلًا)."""
        self._until.pop(provider, None)

    def history_of(self, provider: str) -> list[dict]:
        return list(self._history.get(provider, ()))


def pick_provider(
    candidates: Sequence[Candidate],
    rules: Sequence[RoutingRule] = (),
    cooldowns: ProviderCooldownBook | None = None,
    now: float = 0.0,
) -> RoutingDecision:
    """يختار أفضل مرشح: أرخص ثم أسرع ثم اسم — مع احترام القواعد والتبريد.

    الترتيب: استبعاد غير الأصحاء، ثم التبريد، ثم قياس القواعد، ثم
    (كلفة، زمن، اسم). لا مرشح = قرار بلا اختيار وسبب واضح — لا صمت.
    """
    rejections: list[tuple[str, str]] = []
    alive: list[Candidate] = []
    for candidate in candidates:
        if not candidate.healthy:
            rejections.append((candidate.provider, "غير صحي مبدئيًا"))
            continue
        if cooldowns is not None and cooldowns.is_cooled(candidate.provider, now):
            rejections.append((candidate.provider, "تحت تبريد فشل اعتماد"))
            continue
        ok, reason = evaluate_candidates(candidate, rules)
        if not ok:
            rejections.append((candidate.provider, reason))
            continue
        alive.append(candidate)
    if not alive:
        reason = "لا مرشحين أصلًا" if not candidates else "كل المرشحين استُبعدوا بالقواعد/التبريد"
        return RoutingDecision(chosen=None, reason=reason,
                               rejected=tuple(rejections))
    alive.sort(key=lambda c: (c.expected_cost_cents, c.expected_latency_ms, c.provider))
    chosen = alive[0]
    losers = [c for c in alive if c is not chosen]
    for loser in losers:
        rejections.append((loser.provider, "أغلى أو أبطأ من المختار"))
    return RoutingDecision(chosen=chosen, reason="أفضل كلفة/زمن بين المقبولين",
                           rejected=tuple(rejections))
