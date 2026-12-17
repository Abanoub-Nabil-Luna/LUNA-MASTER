"""اختبارات سجل الرايات: نمط أسماء، انتهاء صلاحية، وتدقيق مقيّد."""

import pytest

from modules.core.luna_feature_flags import (
    FlagRegistry,
    FlagRegistryError,
    FlagSpec,
    render_flags,
)


def _spec(name="quiet_mode", expires_at_ms=0):
    return FlagSpec(name=name, description="وصف تجريبي للراية", expires_at_ms=expires_at_ms)


# -- التسجيل ------------------------------------------------------------------

def test_register_valid_and_duplicate():
    registry = FlagRegistry()
    registry.register(_spec(), at_ms=10)
    assert len(registry) == 1
    with pytest.raises(FlagRegistryError) as err:
        registry.register(_spec())
    assert err.value.code == "flag_duplicate"


def test_spec_validation_codes():
    cases = [
        (_spec(name="Bad-Name"), "name_invalid"),
        (_spec(name="ab"), "name_invalid"),
        (_spec(name="ok_name", ), "description_invalid"),
        (_spec(expires_at_ms=-1), "expiry_invalid"),
    ]
    for spec, expected in cases:
        with pytest.raises(FlagRegistryError) as err:
            FlagSpec(name=spec.name, description=spec.description, expires_at_ms=spec.expires_at_ms)
        assert err.value.code == expected


# -- التقييم والانتهاء --------------------------------------------------------

def test_enable_disable_and_evaluate_reasons():
    registry = FlagRegistry()
    registry.register(_spec(), at_ms=0)
    assert registry.evaluate("quiet_mode", now_ms=5) == (False, "flag_disabled")
    registry.set_enabled("quiet_mode", True, actor="مالك", reason="طلب تجربة", at_ms=10)
    assert registry.evaluate("quiet_mode", now_ms=15) == (True, "flag_enabled")
    registry.set_enabled("quiet_mode", False, actor="مالك", reason="انتهت التجربة", at_ms=20)
    assert registry.is_enabled("quiet_mode", now_ms=25) is False


def test_expired_flag_evaluates_disabled_with_expired_reason():
    registry = FlagRegistry()
    registry.register(_spec(expires_at_ms=100), at_ms=0)
    registry.set_enabled("quiet_mode", True, actor="مالك", reason="تفعيل", at_ms=10)
    assert registry.is_enabled("quiet_mode", now_ms=99) is True
    assert registry.evaluate("quiet_mode", now_ms=100) == (False, "flag_expired")
    assert registry.evaluate("quiet_mode", now_ms=1000) == (False, "flag_expired")


def test_evaluate_unknown_flag_raises():
    registry = FlagRegistry()
    with pytest.raises(FlagRegistryError) as err:
        registry.evaluate("ghost", now_ms=0)
    assert err.value.code == "flag_unknown"


def test_set_enabled_argument_validation():
    registry = FlagRegistry()
    registry.register(_spec(), at_ms=0)
    cases = [
        ("ghost", True, "أ", "سبب", "flag_unknown"),
        ("quiet_mode", True, "  ", "سبب", "actor_invalid"),
        ("quiet_mode", True, "أ", "  ", "reason_invalid"),
        ("quiet_mode", "yes", "أ", "سبب", "enabled_invalid"),
    ]
    for name, enabled, actor, reason, expected in cases:
        with pytest.raises(FlagRegistryError) as err:
            registry.set_enabled(name, enabled, actor=actor, reason=reason, at_ms=0)
        assert err.value.code == expected


# -- التدقيق والعرض -----------------------------------------------------------

def test_audit_trail_newest_first_and_capped():
    registry = FlagRegistry()
    for index in range(5):
        registry.register(_spec(name="flag_{}".format(index)), at_ms=index)
    for index in range(5):
        registry.set_enabled("flag_{}".format(index), True, actor="أ", reason="س{}".format(index), at_ms=100 + index)
    trail = registry.audit_trail()
    assert trail[0].action == "enabled" and trail[0].flag == "flag_4"
    assert trail[1].flag == "flag_3"
    assert trail[-1].action == "registered" and trail[-1].flag == "flag_0"
    # السقف: سجل التدقيق لا يتجاوز الحد الأقصى مهما تراكمت الأسطر.
    for index in range(5, 400):
        registry.set_enabled("flag_0", index % 2 == 0, actor="أ", reason="دورة", at_ms=index)
    assert len(registry.audit_trail()) == 200


def test_snapshot_and_render_deterministic_arabic():
    registry = FlagRegistry()
    registry.register(_spec(name="alpha_flag"), at_ms=0)
    registry.register(_spec(name="beta_flag"), at_ms=0)
    registry.set_enabled("beta_flag", True, actor="أ", reason="تشغيل", at_ms=5)
    assert registry.snapshot() == {"alpha_flag": False, "beta_flag": True}
    rendered = render_flags(registry)
    assert rendered == "الرايات — العدد: 2\n- alpha_flag: معطلة\n- beta_flag: مفعّلة"
    assert rendered == render_flags(registry)
    with pytest.raises(FlagRegistryError):
        render_flags("nope")  # type: ignore[arg-type]
