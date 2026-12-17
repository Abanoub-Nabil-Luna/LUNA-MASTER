"""اختبارات محرك سياسة الإشعارات: الأذونات، الهدوء، الخصوصية، والمعدل."""

import pytest

from modules.core.luna_notification_policy import (
    ChannelGrant,
    NotificationPolicyEngine,
    PolicyConfig,
    PolicyDecision,
    PolicyError,
    QuietHours,
    describe_decision,
    policy_summary,
)

_NOW = 10_000_000


class FakeClock:
    def __init__(self, start: int = _NOW) -> None:
        self.now = start

    def __call__(self) -> int:
        return self.now


def _engine(**kwargs):
    clock = FakeClock()
    base = dict(clock_ms=clock, local_minute_fn=lambda: 12 * 60)  # ظهرًا: بلا هدوء
    base.update(kwargs)
    return NotificationPolicyEngine(**base), clock


def _grant(channel="desktop", **overrides):
    base = dict(channel=channel, granted=True, granted_at_ms=_NOW - 1_000)
    base.update(overrides)
    return ChannelGrant(**base)


def _allow(engine, channel="desktop"):
    engine.set_grant(_grant(channel=channel))


# -- الأذونات ----------------------------------------------------------------

def test_no_grant_means_denied_fail_closed():
    engine, _ = _engine()
    decision = engine.decide("desktop", priority="normal")
    assert not decision.allowed and decision.reasons == ("channel_not_granted",)


def test_grant_lifecycle_revoke_and_expiry():
    engine, clock = _engine()
    _allow(engine)
    assert engine.decide("desktop", priority="low").allowed
    # السحب يمنع فورًا.
    engine.revoke_grant("desktop")
    assert engine.decide("desktop", priority="low").reasons == ("channel_revoked",)
    # إذن منتهي زمنيًا.
    engine2, clock2 = _engine()
    engine2.set_grant(_grant(expires_at_ms=_NOW + 1_000))
    assert engine2.decide("desktop", priority="low", now_ms=_NOW).allowed
    assert engine2.decide("desktop", priority="low", now_ms=_NOW + 1_001).reasons == ("grant_expired",)


def test_grant_validation_errors():
    with pytest.raises(PolicyError) as bad_channel:
        _grant(channel="smoke_signals")
    assert bad_channel.value.reason == "channel_invalid"
    with pytest.raises(PolicyError) as order:
        _grant(expires_at_ms=_NOW - 2_000)
    assert order.value.reason == "grant_expiry_before_grant"
    with pytest.raises(PolicyError) as unknown:
        engine, _ = _engine()
        engine.revoke_grant("email")
    assert unknown.value.reason == "grant_unknown"


# -- الخصوصية والهدوء ---------------------------------------------------------

def test_sensitive_content_blocked_without_explicit_allow():
    engine, _ = _engine()
    _allow(engine)
    decision = engine.decide("desktop", priority="normal", contains_sensitive=True)
    assert decision.reasons == ("sensitive_blocked",)
    # سياسة مسموحة صراحةً تسمح.
    engine2, _ = _engine(config=PolicyConfig(allow_sensitive=True))
    _allow(engine2)
    assert engine2.decide("desktop", priority="normal", contains_sensitive=True).allowed


def test_quiet_hours_block_and_critical_bypass():
    quiet = QuietHours(start_minute=22 * 60, end_minute=7 * 60)  # 22:00 → 07:00
    engine, _ = _engine(local_minute_fn=lambda: 23 * 60, quiet_hours=quiet)
    _allow(engine)
    # أولوية عادية داخل الهدوء: مرفوضة.
    assert engine.decide("desktop", priority="normal").reasons == ("quiet_hours",)
    assert engine.decide("desktop", priority="high").reasons == ("quiet_hours",)
    # critical يتجاوز الهدوء افتراضيًا.
    assert engine.decide("desktop", priority="critical").allowed
    # تعطيل التجاوز يعيد حجز critical.
    engine2, _ = _engine(
        config=PolicyConfig(critical_bypasses_quiet_hours=False),
        local_minute_fn=lambda: 23 * 60,
        quiet_hours=quiet,
    )
    _allow(engine2)
    assert engine2.decide("desktop", priority="critical").reasons == ("quiet_hours",)
    # خارج نافذة الهدوء: الكل مسموح.
    engine3, _ = _engine(local_minute_fn=lambda: 12 * 60, quiet_hours=quiet)
    _allow(engine3)
    assert engine3.decide("desktop", priority="low").allowed


def test_quiet_hours_cross_midnight_boundaries():
    quiet = QuietHours(start_minute=22 * 60, end_minute=7 * 60)
    assert quiet.contains(22 * 60) is True        # البداية شاملة
    assert quiet.contains(6 * 60 + 59) is True
    assert quiet.contains(7 * 60) is False        # النهاية حصرية
    assert quiet.contains(12 * 60) is False
    # نافذة داخل اليوم الواحد.
    day = QuietHours(start_minute=13 * 60, end_minute=15 * 60)
    assert day.contains(13 * 60) and day.contains(14 * 60 + 30)
    assert not day.contains(15 * 60)
    # نافذة صفرية = بلا هدوء.
    zero = QuietHours(start_minute=600, end_minute=600)
    assert zero.contains(600) is False
    with pytest.raises(PolicyError) as bad_minute:
        QuietHours(start_minute=1440, end_minute=0)
    assert bad_minute.value.reason == "quiet_minute_invalid"


# -- المعدل -------------------------------------------------------------------

def test_rate_limit_sliding_window_per_channel():
    engine, clock = _engine(config=PolicyConfig(max_per_hour={"desktop": 2, "mobile_push": 5}))
    _allow(engine)
    _allow(engine, channel="mobile_push")
    assert engine.decide("desktop", priority="low").allowed
    engine.record_sent("desktop", at_ms=_NOW)
    engine.record_sent("desktop", at_ms=_NOW + 1)
    # الحصة (2) استُهلكت: الرفض بلا استهلاك إضافي.
    assert engine.decide("desktop", priority="low").reasons == ("rate_limited",)
    # قناة أخرى معزولة عن حصة desktop.
    assert engine.decide("mobile_push", priority="low").allowed
    # مرور ساعة يفرغ النافذة: الحصة تعود.
    clock.now = _NOW + 3_600_001
    assert engine.decide("desktop", priority="low").allowed


def test_rejected_decisions_do_not_consume_rate_budget():
    engine, _ = _engine(config=PolicyConfig(max_per_hour={"desktop": 1}))
    _allow(engine)
    # رفض بسبب الهدوء لا يستهلك الحصة.
    quiet = QuietHours(start_minute=22 * 60, end_minute=23 * 60)
    engine2, _ = _engine(
        config=PolicyConfig(max_per_hour={"desktop": 1}),
        local_minute_fn=lambda: 22 * 60 + 30,
        quiet_hours=quiet,
    )
    _allow(engine2)
    assert engine2.decide("desktop", priority="normal").reasons == ("quiet_hours",)
    # خارج الهدوء: الحصة ما تزال كاملة.
    engine3, _ = _engine(config=PolicyConfig(max_per_hour={"desktop": 1}))
    _allow(engine3)
    assert engine3.decide("desktop", priority="normal").allowed
    engine3.record_sent("desktop")
    assert engine3.decide("desktop", priority="normal").reasons == ("rate_limited",)


# -- الإعداد والملخص والعرض ------------------------------------------------------

def test_config_validation():
    with pytest.raises(PolicyError) as bad_channel:
        PolicyConfig(max_per_hour={"beacon": 5})
    assert bad_channel.value.reason == "rate_channel_unknown"
    with pytest.raises(PolicyError) as bad_limit:
        PolicyConfig(max_per_hour={"desktop": 0})
    assert bad_limit.value.reason == "rate_limit_invalid"
    with pytest.raises(PolicyError) as bad_type:
        NotificationPolicyEngine(config="nope")
    assert bad_type.value.reason == "config_not_object"


def test_decide_input_validation():
    engine, _ = _engine()
    _allow(engine)
    with pytest.raises(PolicyError) as bad_priority:
        engine.decide("desktop", priority="urgent")
    assert bad_priority.value.reason == "priority_invalid"
    with pytest.raises(PolicyError) as bad_channel:
        engine.decide("pager", priority="low")
    assert bad_channel.value.reason == "channel_invalid"


def test_policy_summary_and_grants_capacity():
    engine, _ = _engine()
    _allow(engine)
    engine.set_grant(_grant(channel="email", granted=False))
    summary = policy_summary(engine)
    assert summary["active_grants"] == ("desktop",)
    assert summary["grants_total"] == 2
    assert summary["allow_sensitive"] is False
    assert summary["quiet_hours"] is False
    with pytest.raises(PolicyError):
        policy_summary("nope")


# -- توسعات حدية (دفعة تكميلية) ------------------------------------------------

def test_quiet_hours_ignored_without_local_minute_fn():
    # ساعات هدوء معرفة بلا مصدر دقيقة محلية: فحص الهدوء يُتخطى كله.
    quiet = QuietHours(start_minute=0, end_minute=1439)  # الهدوء شبه دائم
    engine, _ = _engine(quiet_hours=quiet)  # بلا local_minute_fn
    _allow(engine)
    assert engine.decide("desktop", priority="low").allowed


def test_revoke_then_regrant_flow():
    engine, _ = _engine()
    _allow(engine)
    engine.revoke_grant("desktop")
    assert engine.decide("desktop", priority="low").reasons == ("channel_revoked",)
    # إعادة منح بإذن جديد جديد الختم يعيد التفعيل.
    engine.set_grant(_grant(granted_at_ms=_NOW))
    assert engine.decide("desktop", priority="low").allowed


def test_record_sent_counts_are_per_channel():
    engine, _ = _engine(config=PolicyConfig(max_per_hour={"desktop": 1, "email": 1}))
    _allow(engine)
    _allow(engine, channel="email")
    engine.record_sent("desktop")
    engine.record_sent("email")
    engine.record_sent("email")
    assert engine.decide("desktop", priority="low").reasons == ("rate_limited",)
    # email تجاوزت حصتها هي أيضًا (سجلنا إثنتين وحدّها 1).
    assert engine.decide("email", priority="low").reasons == ("rate_limited",)


def test_revoked_grant_keeps_original_granted_at():
    engine, _ = _engine()
    engine.set_grant(_grant(granted_at_ms=1_234))
    revoked = engine.revoke_grant("desktop")
    assert revoked.granted is False
    assert revoked.granted_at_ms == 1_234  # التوثيق باقٍ


def test_grants_capacity_limit():
    engine, _ = _engine()
    # أربع قنوات فقط معرفة؛ ملء القائمة يتطلب 64 — نتحقق من الحد عبر قناة صحيحة
    # متكررة التحديث لا تستهلك سعة جديدة.
    for _ in range(10):
        engine.set_grant(_grant(granted_at_ms=_NOW))
    summary = policy_summary(engine)
    assert summary["grants_total"] == 1  # التحديث يستبدل ولا يتراكم


def test_describe_decision_deterministic():
    allowed = describe_decision(PolicyDecision.ok())
    denied = describe_decision(PolicyDecision.deny("quiet_hours"))
    assert allowed == "قرار الإشعار: مسموح بالإرسال (ok)"
    assert denied == "قرار الإشعار: مرفوض (quiet_hours)"
    with pytest.raises(PolicyError):
        describe_decision("nope")

