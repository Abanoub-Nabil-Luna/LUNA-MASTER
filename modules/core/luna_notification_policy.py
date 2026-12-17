"""Notification policy engine: channel grants, quiet hours, rate limits (#21).

System #21 audit gap "إشعارات Push اختيارية مع إذن المستخدم وإعدادات الهدوء
والخصوصية": the Android delivery layer is device-bound, but the POLICY that
gates it is pure logic and belongs in the repo. This module implements exactly
that policy layer, fail-closed by default:

- Nothing is delivered anywhere without an explicit, unexpired channel grant.
- Quiet hours block normal/low/high priorities; "critical" bypasses quiet hours
  (documented override) but still requires a valid grant.
- Sensitive content is blocked unless explicitly allowed in the policy config.
- A bounded sliding-window rate limiter per channel prevents floods.

No I/O: clocks (wall + local-minute-of-day) are injectable, state is in-memory
and bounded. The transport layer consults this engine before sending.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field, replace
from typing import Any, Mapping

__all__ = [
    "PRIORITIES",
    "VALID_CHANNELS",
    "ChannelGrant",
    "NotificationPolicyEngine",
    "PolicyConfig",
    "PolicyDecision",
    "PolicyError",
    "QuietHours",
    "describe_decision",
    "policy_summary",
]

VALID_CHANNELS = frozenset({"desktop", "mobile_push", "email", "sound"})
PRIORITIES = frozenset({"low", "normal", "high", "critical"})

_MINUTES_PER_DAY = 24 * 60
_MAX_GRANTS = 64
_MAX_RATE_EVENTS = 2_000
_MAX_RATE_PER_HOUR_LIMIT = 1_000


class PolicyError(ValueError):
    """خطأ في سياسة الإشعارات مع رمز سبب قابل للفحص."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(f"{reason}" + (f": {detail}" if detail else ""))
        self.reason = reason


def _check_ms(value: Any, reason: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 2 ** 53:
        raise PolicyError(reason)
    return value


@dataclass(frozen=True)
class ChannelGrant:
    """إذن قناة صريح من المستخدم — بلا إذن ساري لا شيء يُرسل."""

    channel: str
    granted: bool
    granted_at_ms: int
    expires_at_ms: "int | None" = None

    def __post_init__(self) -> None:
        if self.channel not in VALID_CHANNELS:
            raise PolicyError("channel_invalid", str(self.channel)[:30])
        if not isinstance(self.granted, bool):
            raise PolicyError("granted_invalid")
        _check_ms(self.granted_at_ms, "timestamp_invalid")
        if self.expires_at_ms is not None:
            _check_ms(self.expires_at_ms, "timestamp_invalid")
            if self.expires_at_ms < self.granted_at_ms:
                raise PolicyError("grant_expiry_before_grant")

    def is_active(self, *, now_ms: int) -> bool:
        """الإذن ساري؟ السحب يُمثّل بـ granted=False، والانتهاء الزمني مطلق."""
        if not self.granted:
            return False
        if self.expires_at_ms is not None and now_ms >= self.expires_at_ms:
            return False
        return True


@dataclass(frozen=True)
class QuietHours:
    """نافذة هدوء يومية بدقائق محلية: البداية شاملة والنهاية حصرية."""

    start_minute: int
    end_minute: int

    def __post_init__(self) -> None:
        for name, value in (("start_minute", self.start_minute), ("end_minute", self.end_minute)):
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value < _MINUTES_PER_DAY:
                raise PolicyError("quiet_minute_invalid", name)

    def contains(self, minute_of_day: int) -> bool:
        """هل الدقيقة داخل نافذة الهدوء؟ النوافذ العابرة لمنتصف الليل مدعومة."""
        if isinstance(minute_of_day, bool) or not isinstance(minute_of_day, int) or not 0 <= minute_of_day < _MINUTES_PER_DAY:
            raise PolicyError("minute_of_day_invalid")
        if self.start_minute == self.end_minute:
            return False  # نافذة صفرية = بلا هدوء
        if self.start_minute < self.end_minute:
            return self.start_minute <= minute_of_day < self.end_minute
        # عابرة لمنتصف الليل: 22:00 → 07:00.
        return minute_of_day >= self.start_minute or minute_of_day < self.end_minute


@dataclass(frozen=True)
class PolicyConfig:
    """إعدادات السياسة: حساسية، أولوية الهدوء، وحدود المعدل لكل قناة."""

    allow_sensitive: bool = False
    critical_bypasses_quiet_hours: bool = True
    max_per_hour: Mapping[str, int] = field(default_factory=lambda: {"desktop": 60, "mobile_push": 30, "email": 10, "sound": 120})

    def __post_init__(self) -> None:
        if not isinstance(self.allow_sensitive, bool):
            raise PolicyError("allow_sensitive_invalid")
        if not isinstance(self.critical_bypasses_quiet_hours, bool):
            raise PolicyError("bypass_invalid")
        if not isinstance(self.max_per_hour, Mapping):
            raise PolicyError("rate_map_invalid")
        extra = set(self.max_per_hour.keys()) - VALID_CHANNELS
        if extra:
            raise PolicyError("rate_channel_unknown", ",".join(sorted(extra))[:60])
        for channel, limit in self.max_per_hour.items():
            if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= _MAX_RATE_PER_HOUR_LIMIT:
                raise PolicyError("rate_limit_invalid", str(channel)[:30])


@dataclass(frozen=True)
class PolicyDecision:
    """قرار إرسال مجمّد: مسموح/مرفوض مع أسباب مرتبة قابلة للفحص."""

    allowed: bool
    reasons: "tuple[str, ...]" = ()

    @classmethod
    def ok(cls) -> "PolicyDecision":
        return cls(allowed=True, reasons=("ok",))

    @classmethod
    def deny(cls, *reasons: str) -> "PolicyDecision":
        return cls(allowed=False, reasons=tuple(reasons) or ("denied",))


class NotificationPolicyEngine:
    """محرك قرار الإشعارات: إذن <- حساسية <- هدوء <- معدل (بترتيب صارم).

    الحالة المتغيرة الوحيدة هي نوافذ المعدل؛ القرارات المرفوضة لا تستهلك
    حصة المعدل (فشل مغلق: الرفض لا يعاقب الإرساليات الشرعية اللاحقة).
    ليست خيط-الآمان عمدًا (استهلاك مفرد-الخيط في طبقة النقل).
    """

    def __init__(
        self,
        config: PolicyConfig | None = None,
        *,
        clock_ms=None,
        local_minute_fn=None,
        quiet_hours: QuietHours | None = None,
    ) -> None:
        self._config = config or PolicyConfig()
        if not isinstance(self._config, PolicyConfig):
            raise PolicyError("config_not_object")
        if quiet_hours is not None and not isinstance(quiet_hours, QuietHours):
            raise PolicyError("quiet_hours_not_object")
        self._quiet_hours = quiet_hours
        self._clock_ms = clock_ms or (lambda: 0)
        self._local_minute_fn = local_minute_fn
        self._grants: "dict[str, ChannelGrant]" = {}
        self._sent: "dict[str, deque]" = {}

    # -- الأذونات ----------------------------------------------------------

    def set_grant(self, grant: ChannelGrant) -> ChannelGrant:
        """تعيين/تحديث إذن قناة — عدد القنوات محدود."""
        if not isinstance(grant, ChannelGrant):
            raise PolicyError("grant_not_object")
        if grant.channel not in self._grants and len(self._grants) >= _MAX_GRANTS:
            raise PolicyError("grants_capacity_full")
        self._grants[grant.channel] = grant
        return grant

    def revoke_grant(self, channel: str) -> ChannelGrant:
        """سحب إذن: granted=False مع احتفاظ بطابع المنح للتوثيق."""
        if channel not in VALID_CHANNELS:
            raise PolicyError("channel_invalid", str(channel)[:30])
        current = self._grants.get(channel)
        if current is None:
            raise PolicyError("grant_unknown", str(channel)[:30])
        revoked = replace(current, granted=False)
        self._grants[channel] = revoked
        return revoked

    # -- المعدل -------------------------------------------------------------

    def record_sent(self, channel: str, *, at_ms: "int | None" = None) -> int:
        """تسجيل إرسالية فعلية داخل نافذة المعدل — استهلاك حصة صريح."""
        if channel not in VALID_CHANNELS:
            raise PolicyError("channel_invalid", str(channel)[:30])
        if at_ms is None:
            at_ms = self._clock_ms()
        _check_ms(at_ms, "timestamp_invalid")
        window = self._sent.setdefault(channel, deque())
        window.append(at_ms)
        while len(window) > _MAX_RATE_EVENTS:
            window.popleft()
        return self._count_in_window(channel, at_ms)

    def _count_in_window(self, channel: str, now_ms: int) -> int:
        window = self._sent.get(channel)
        if not window:
            return 0
        hour_ms = 3_600_000
        while window and now_ms - window[0] >= hour_ms:
            window.popleft()
        return len(window)

    # -- القرار --------------------------------------------------------------

    def decide(
        self,
        channel: str,
        *,
        priority: str,
        contains_sensitive: bool = False,
        now_ms: "int | None" = None,
    ) -> PolicyDecision:
        """قرار الإرسال الكامل — أول فشل يوقف ولا تُجمع تجاوزات لاحقة."""
        if channel not in VALID_CHANNELS:
            raise PolicyError("channel_invalid", str(channel)[:30])
        if priority not in PRIORITIES:
            raise PolicyError("priority_invalid", str(priority)[:20])
        if not isinstance(contains_sensitive, bool):
            raise PolicyError("sensitive_flag_invalid")
        if now_ms is None:
            now_ms = self._clock_ms()
        _check_ms(now_ms, "timestamp_invalid")

        # 1) الإذن أولًا: بلا إذن ساري لا يُنظر لما بعده.
        grant = self._grants.get(channel)
        if grant is None:
            return PolicyDecision.deny("channel_not_granted")
        if not grant.granted:
            return PolicyDecision.deny("channel_revoked")
        if not grant.is_active(now_ms=now_ms):
            return PolicyDecision.deny("grant_expired")

        # 2) الخصوصية: المحتوى الحساس يحتاج سماحًا صريحًا في الإعداد.
        if contains_sensitive and not self._config.allow_sensitive:
            return PolicyDecision.deny("sensitive_blocked")

        # 3) ساعات الهدوء: critical يتجاوزها فقط إذا سمح الإعداد.
        if self._quiet_hours is not None and self._local_minute_fn is not None:
            in_quiet = self._quiet_hours.contains(self._local_minute_fn())
            if in_quiet and not (priority == "critical" and self._config.critical_bypasses_quiet_hours):
                return PolicyDecision.deny("quiet_hours")

        # 4) المعدل: نافذة ساعة منزلقة لكل قناة.
        limit = self._config.max_per_hour.get(channel)
        if limit is not None:
            used = self._count_in_window(channel, now_ms)
            if used >= limit:
                return PolicyDecision.deny("rate_limited")

        return PolicyDecision.ok()


def describe_decision(decision: Any) -> str:
    """وصف عربي حتمي لقرار الإشعار — للسجلات والمعاينات فقط، بلا أي I/O."""
    if not isinstance(decision, PolicyDecision):
        raise PolicyError("decision_not_object")
    label = "مسموح بالإرسال" if decision.allowed else "مرفوض"
    return "قرار الإشعار: {} ({})".format(label, "، ".join(decision.reasons))


def policy_summary(engine: Any) -> "dict[str, Any]":
    """ملخص حتمي لقراءة الحالة: الأذونات السارية وحدود المعدل."""
    if not isinstance(engine, NotificationPolicyEngine):
        raise PolicyError("engine_not_object")
    now = engine._clock_ms()
    active = sorted(
        channel for channel, grant in engine._grants.items() if grant.is_active(now_ms=now)
    )
    return {
        "active_grants": tuple(active),
        "grants_total": len(engine._grants),
        "allow_sensitive": engine._config.allow_sensitive,
        "quiet_hours": engine._quiet_hours is not None,
        "rate_channels": tuple(sorted(engine._config.max_per_hour.keys())),
    }

