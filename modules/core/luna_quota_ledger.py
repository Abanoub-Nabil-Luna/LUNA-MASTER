"""Per-key sliding-window quota ledger (bounded, injectable clock).

A pure accounting ledger: each key owns a sliding window of consumption
timestamps; consuming beyond the limit within the window is refused with an
exact retry-after. لا جدولة ولا خيوط ولا شبكة — محاسبة صرفة تستهلكها الطبقات
الأعلى لحماية أي مورد محدود (تنبيهات، أوامر، صادرات).

Design:
- QuotaConfig مجمّدة: حد النافذة، عرض النافذة بالمللي، سقف المفاتيح؛
- consume(key, amount, now_ms): يُسجل فقط ما يسمح به الحد، ويرفض الزائد
  بقرار كامل (المتبقي، بعد-كم-مللي يعاد المحاولة)؛
- النافذة المنزلقة: الطوابع الأقدم من العرض تسقط محاسبيًا أولًا؛
- سقف المفاتيح: عند الامتلاء تُبعد أولًا المفاتيح الأكثر خمولًا داخل نوافذها؛
- كل الطوابع من مدخل المستدعي (now_ms) — لا ساعة نظام خفية داخل الوحدة.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Deque

from collections import deque

# حدود صارمة.
_MAX_KEYS = 500
_MAX_LIMIT = 10_000
_MAX_WINDOW_MS = 86_400_000  # يوم كامل حدًا أعلى للنافذة


class QuotaLedgerError(ValueError):
    """خطأ استخدام دفتر الحصص: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class QuotaConfig:
    """سياسة حصة واحدة: حد داخل نافذة زمنية منزلقة."""

    limit: int
    window_ms: int
    max_keys: int = _MAX_KEYS

    def __post_init__(self) -> None:
        if not isinstance(self.limit, int) or isinstance(self.limit, bool) or self.limit < 1 or self.limit > _MAX_LIMIT:
            raise QuotaLedgerError("limit_invalid", "الحد يجب أن يكون عددًا صحيحًا بين 1 و " + str(_MAX_LIMIT))
        if not isinstance(self.window_ms, int) or isinstance(self.window_ms, bool) or self.window_ms < 1 or self.window_ms > _MAX_WINDOW_MS:
            raise QuotaLedgerError("window_invalid", "النافذة يجب أن تكون عددًا صحيحًا بالمللي بين 1 و " + str(_MAX_WINDOW_MS))
        if not isinstance(self.max_keys, int) or isinstance(self.max_keys, bool) or self.max_keys < 1 or self.max_keys > _MAX_KEYS:
            raise QuotaLedgerError("max_keys_invalid", "سقف المفاتيح يجب أن يكون عددًا صحيحًا بين 1 و " + str(_MAX_KEYS))


@dataclass(frozen=True)
class ConsumeResult:
    """قرار استهلاك واحد: مسموح أو مرفوع بعد انتظار محدد بالمللي."""

    key: str
    allowed: bool
    used_in_window: int
    remaining: int
    retry_after_ms: int = 0

    @property
    def refused(self) -> bool:
        return not self.allowed


class QuotaLedger:
    """دفتر حصص لكل مفتاح بنافذة منزلقة وحدود صارمة."""

    def __init__(self, config: QuotaConfig) -> None:
        if not isinstance(config, QuotaConfig):
            raise QuotaLedgerError("config_invalid", "الإعدادات يجب أن تكون QuotaConfig")
        self._config = config
        self._windows: dict[str, Deque[int]] = {}

    @property
    def config(self) -> QuotaConfig:
        return self._config

    # -- المحاسبة ------------------------------------------------------------

    def consume(self, key: str, amount: int = 1, now_ms: int = 0) -> ConsumeResult:
        """يستهلك من حصة المفتاح داخل النافذة المنزلقة عند now_ms."""
        if not isinstance(key, str) or not key:
            raise QuotaLedgerError("key_invalid", "المفتاح يجب أن يكون نصًا غير فارغ")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount < 1 or amount > self._config.limit:
            raise QuotaLedgerError("amount_invalid", "الكمية يجب أن تكون عددًا صحيحًا بين 1 و الحد")
        if not isinstance(now_ms, int) or isinstance(now_ms, bool) or now_ms < 0:
            raise QuotaLedgerError("now_invalid", "الطابع الزمني يجب أن يكون عددًا صحيحًا غير سالب")
        if key not in self._windows:
            self._admit_key(key)
        window = self._windows[key]
        self._prune(window, now_ms)
        used = len(window)
        remaining = self._config.limit - used
        if amount <= remaining:
            for _ in range(amount):
                window.append(now_ms)
            return ConsumeResult(
                key=key,
                allowed=True,
                used_in_window=used + amount,
                remaining=self._config.limit - used - amount,
            )
        oldest_in_window = window[0] if window else now_ms
        # يعاد المحاولة عندما يسقط أقدم طابع من النافذة.
        retry_after = max(1, oldest_in_window + self._config.window_ms - now_ms)
        return ConsumeResult(
            key=key,
            allowed=False,
            used_in_window=used,
            remaining=remaining,
            retry_after_ms=retry_after,
        )

    def used(self, key: str, now_ms: int) -> int:
        """كم استُهلك فعليًا داخل النافذة الآن (بلا تسجيل)."""
        if key not in self._windows:
            return 0
        window = self._windows[key]
        self._prune(window, now_ms)
        return len(window)

    # -- إدارة المفاتيح -------------------------------------------------------

    def _admit_key(self, key: str) -> None:
        if len(self._windows) < self._config.max_keys:
            self._windows[key] = deque()
            return
        victim = self._idlest_key()
        if victim is None:
            raise QuotaLedgerError("capacity_full", "سقف المفاتيح ممتلئ ولا مرشح للإخلاء")
        del self._windows[victim]
        self._windows[key] = deque()

    def _idlest_key(self) -> str | None:
        """المفتاح الأكثر خمولًا: أقدم طابع في نافذته، وإلا فأول مفتاح."""
        best_key: str | None = None
        best_stamp: int | None = None
        for key, window in self._windows.items():
            oldest = window[0] if window else -1
            if best_stamp is None or oldest < best_stamp:
                best_stamp = oldest
                best_key = key
        return best_key

    def _prune(self, window: Deque[int], now_ms: int) -> None:
        horizon = now_ms - self._config.window_ms
        while window and window[0] <= horizon:
            window.popleft()

    def keys(self) -> tuple[str, ...]:
        """المفاتيح الحية بترتيب حتمي."""
        return tuple(sorted(self._windows))


def render_quota_decision(result: ConsumeResult) -> str:
    """يرندر قرار استهلاك عربيًا بشكل حتمي."""
    if not isinstance(result, ConsumeResult):
        raise QuotaLedgerError("decision_invalid", "المُرندَر يجب أن يكون ConsumeResult")
    if result.allowed:
        return (
            "حصة " + result.key + " — مسموح | داخل النافذة: " + str(result.used_in_window)
            + " | المتبقي: " + str(result.remaining)
        )
    return (
        "حصة " + result.key + " — مرفوض حتى: " + str(result.retry_after_ms) + " مللي"
        + " | داخل النافذة: " + str(result.used_in_window)
    )


__all__ = [
    "QuotaConfig",
    "QuotaLedgerError",
    "ConsumeResult",
    "QuotaLedger",
    "render_quota_decision",
]
