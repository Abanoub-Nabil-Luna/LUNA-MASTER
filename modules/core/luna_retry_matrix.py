"""Retry-policy matrix per error class, deterministic and fail-closed (pure).

Decides — for a classified error and a finished attempt — whether to retry,
after how long (exponential backoff with an exact cap), and when the budget
is exhausted. لا تنفيذ فعلي ولا ساعة نظام: كل شيء دوال صرفة على مدخلات
المستدعي، وكل رفض له سبب رمزي واضح.

Design:
- معجم أصناف الأخطاء: عابرة، دائمة، خنق، مصادقة — الدائمة والمصادقة لا
  يُعادان أبدًا (فشل مغلق)، والعابرة تُعاد ضمن ميزانية، والخنق يُعاد
  بتأخير خارجي ممرر صراحةً؛
- RetryPolicy مجمّدة: محاولات قصوى، أساس تأخير، مضاعف، سقف تأخير؛
- RetryDecider: قرار لكل (صنف، رقم المحاولة، تأخير الخنق المُبلغ)؛
- مصفوفة عامة render_matrix: جدول عربي حتمي للسياسة كلها.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود ومعجم صريح.
_MAX_ATTEMPTS = 8
_MAX_DELAY_MS = 15 * 60_000  # ربع ساعة أقصى تأخير مفرد

CLASS_TRANSIENT = "transient"
CLASS_PERMANENT = "permanent"
CLASS_THROTTLED = "throttled"
CLASS_AUTH = "auth"
ERROR_CLASSES = (CLASS_TRANSIENT, CLASS_PERMANENT, CLASS_THROTTLED, CLASS_AUTH)

_DECISION_RETRY = "retry"
_DECISION_STOP = "stop"

_REASON_BUDGET_EXHAUSTED = "budget_exhausted"
_REASON_NOT_RETRYABLE = "class_not_retryable"
_REASON_DELAY_CAPPED = "delay_capped"


class RetryMatrixError(ValueError):
    """خطأ استخدام مصفوفة إعادة المحاولة: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class RetryPolicy:
    """سياسة واحدة: ميزانية محاولات وشكل التأخير التصاعدي."""

    max_attempts: int = 3
    base_delay_ms: int = 1000
    multiplier: int = 2
    max_delay_ms: int = 30_000

    def __post_init__(self) -> None:
        checks = (
            ("max_attempts", self.max_attempts, 1, _MAX_ATTEMPTS),
            ("base_delay_ms", self.base_delay_ms, 1, _MAX_DELAY_MS),
            ("multiplier", self.multiplier, 1, 10),
            ("max_delay_ms", self.max_delay_ms, 1, _MAX_DELAY_MS),
        )
        for name, value, low, high in checks:
            if not isinstance(value, int) or isinstance(value, bool) or value < low or value > high:
                raise RetryMatrixError(
                    name + "_invalid",
                    name + " يجب أن يكون عددًا صحيحًا بين " + str(low) + " و " + str(high),
                )
        if self.max_delay_ms < self.base_delay_ms:
            raise RetryMatrixError("delay_range_invalid", "سقف التأخير يجب أن يكون لا يقل عن الأساس")


@dataclass(frozen=True)
class RetryDecision:
    """قرار محاولة تالية: هل نعيد، وبأي تأخير، ولأي سبب."""

    error_class: str
    attempt: int
    decision: str
    delay_ms: int
    reason: str

    @property
    def will_retry(self) -> bool:
        return self.decision == _DECISION_RETRY


class RetryDecider:
    """مقرر إعادة المحاولة: مصفوفة أصناف × محاولات بسياسة واحدة."""

    def __init__(self, policy: RetryPolicy | None = None) -> None:
        self._policy = policy or RetryPolicy()

    @property
    def policy(self) -> RetryPolicy:
        return self._policy

    def decide(self, error_class: str, attempt: int, reported_delay_ms: int = 0) -> RetryDecision:
        """يقرر بعد فشل محاولة: attempt رقم المحاولة الفاشلة (يبدأ من 1).

        reported_delay_ms: تأخير خنق أبلغ عنه الطرف الآخر (يُحترم مع السقف).
        """
        if error_class not in ERROR_CLASSES:
            raise RetryMatrixError("class_invalid", "صنف الخطأ خارج المعجم: " + str(error_class))
        if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
            raise RetryMatrixError("attempt_invalid", "رقم المحاولة يجب أن يكون عددًا صحيحًا يبدأ من 1")
        if not isinstance(reported_delay_ms, int) or isinstance(reported_delay_ms, bool) or reported_delay_ms < 0:
            raise RetryMatrixError("reported_delay_invalid", "التأخير المُبلغ يجب أن يكون عددًا صحيحًا غير سالب")
        base = RetryDecision(
            error_class=error_class,
            attempt=attempt,
            decision=_DECISION_STOP,
            delay_ms=0,
            reason=_REASON_NOT_RETRYABLE,
        )
        if error_class in (CLASS_PERMANENT, CLASS_AUTH):
            return base  # فشل مغلق: هذان الصنفان لا يُعادان مهما كانت الميزانية
        if attempt >= self._policy.max_attempts:
            return RetryDecision(
                error_class=error_class,
                attempt=attempt,
                decision=_DECISION_STOP,
                delay_ms=0,
                reason=_REASON_BUDGET_EXHAUSTED,
            )
        if error_class == CLASS_THROTTLED:
            delay = reported_delay_ms if reported_delay_ms > 0 else self._backoff(attempt)
            capped = min(delay, self._policy.max_delay_ms)
            reason = _REASON_DELAY_CAPPED if capped < delay else "throttle_respected"
            return RetryDecision(
                error_class=error_class,
                attempt=attempt,
                decision=_DECISION_RETRY,
                delay_ms=capped,
                reason=reason,
            )
        return RetryDecision(
            error_class=error_class,
            attempt=attempt,
            decision=_DECISION_RETRY,
            delay_ms=self._backoff(attempt),
            reason="backoff",
        )

    def _backoff(self, attempt: int) -> int:
        """تأخير تصاعدي: أساس × مضاعف^(attempt-1) بسقف السياسة."""
        delay = self._policy.base_delay_ms
        for _ in range(attempt - 1):
            delay = delay * self._policy.multiplier
            if delay >= self._policy.max_delay_ms:
                return self._policy.max_delay_ms
        return min(delay, self._policy.max_delay_ms)

    def matrix(self) -> tuple[tuple[str, ...], ...]:
        """المصفوفة الكاملة: صف لكل صنف عبر كل المحاولات الممكنة."""
        rows: list[tuple[str, ...]] = []
        for error_class in ERROR_CLASSES:
            row = [error_class]
            for attempt in range(1, self._policy.max_attempts + 1):
                decision = self.decide(error_class, attempt)
                row.append(decision.decision + ":" + str(decision.delay_ms))
            rows.append(tuple(row))
        return tuple(rows)


_HEADER_AR = "المصفوفة — الصنف | "


def render_matrix(decider: RetryDecider) -> str:
    """يرندر المصفوفة عربيًا بشكل حتمي: صفوف الأصناف بأعمدة المحاولات."""
    if not isinstance(decider, RetryDecider):
        raise RetryMatrixError("decider_invalid", "المُرندَر يجب أن يكون RetryDecider")
    policy = decider.policy
    header = (
        "مصفوفة إعادة المحاولة — محاولات: " + str(policy.max_attempts)
        + " | أساس: " + str(policy.base_delay_ms)
        + " | سقف: " + str(policy.max_delay_ms)
    )
    lines = [header]
    for row in decider.matrix():
        lines.append("- " + row[0] + " → " + " | ".join(row[1:]))
    return "\n".join(lines)


__all__ = [
    "RetryMatrixError",
    "RetryPolicy",
    "RetryDecision",
    "RetryDecider",
    "render_matrix",
    "CLASS_TRANSIENT",
    "CLASS_PERMANENT",
    "CLASS_THROTTLED",
    "CLASS_AUTH",
]
