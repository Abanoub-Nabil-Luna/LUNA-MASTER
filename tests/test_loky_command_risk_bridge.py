"""اختبارات جسر مخاطر الأوامر: تصنيف حقيقي، خرائط سياسة، وتسجيل مقيد."""

import pytest

from modules.core.loky_command_dashboard import DashboardModel, RiskLevel
from modules.core.loky_command_risk_bridge import (
    BridgeError,
    RegistrationPlan,
    RiskMapping,
    describe_plan,
    plan_registration,
    register_command,
)


class FakeClock:
    def __init__(self, start: int = 5_000) -> None:
        self.now = start

    def __call__(self) -> int:
        return self.now


def _model():
    return DashboardModel(clock_ms=FakeClock())


# -- الخطة: تكامل حقيقي مع المصنّف ---------------------------------------------

def test_safe_command_maps_to_low_without_approval():
    plan = plan_registration("dir", "عرض-مجلد")
    assert plan.blocked is False
    assert plan.level == "safe"
    assert plan.risk is RiskLevel.LOW
    assert plan.approval_required is False
    assert plan.reasons == ("ok",)


def test_caution_command_maps_to_medium_with_approval_by_default():
    # powershell في مجموعة الحذر بالمصنّف.
    plan = plan_registration("powershell -Command Get-Date", "فحص-تاريخ")
    assert plan.blocked is False
    assert plan.level == "caution"
    assert plan.risk is RiskLevel.MEDIUM
    assert plan.approval_required is True


def test_caution_approval_can_be_relaxed_by_policy():
    plan = plan_registration(
        "powershell -Command Get-Date", "فحص-تاريخ",
        mapping=RiskMapping(caution_approval_required=False),
    )
    assert plan.approval_required is False
    assert plan.risk is RiskLevel.MEDIUM


def test_destructive_command_maps_to_high_with_mandatory_approval():
    plan = plan_registration("del important.txt", "حذف-ملف")
    assert plan.blocked is False
    assert plan.level == "destructive"
    assert plan.risk is RiskLevel.HIGH
    assert plan.approval_required is True


def test_critical_command_is_always_blocked():
    plan = plan_registration("format c:", "تهيئة-قرص")
    assert plan.blocked is True
    assert plan.level == "critical"
    assert plan.risk is None
    assert plan.reasons == ("level_critical_blocked",)
    # حتى سياسة متساهلة لا تُلغي حجز critical.
    relaxed = plan_registration("format c:", "تهيئة-قرص", mapping=RiskMapping(caution_approval_required=False))
    assert relaxed.blocked is True


def test_oversized_command_blocked_by_bridge_limit():
    plan = plan_registration("x" * 100_001, "ضخم")
    assert plan.blocked is True
    assert plan.reasons == ("bridge_limit_exceeded",)


def test_empty_and_non_string_commands_rejected():
    with pytest.raises(BridgeError) as empty:
        plan_registration("   ", "فارغ")
    assert empty.value.reason == "command_empty"
    with pytest.raises(BridgeError) as not_str:
        plan_registration(None, "ليس-نصًا")  # type: ignore[arg-type]
    assert not_str.value.reason == "command_not_string"


def test_display_name_validation():
    with pytest.raises(BridgeError) as too_long:
        plan_registration("dir", "س" * 81)
    assert too_long.value.reason == "name_invalid"
    with pytest.raises(BridgeError) as empty_name:
        plan_registration("dir", "   ")
    assert empty_name.value.reason == "name_invalid"
    # الاسم يُقص من الحواف حتميًا.
    assert plan_registration("dir", "  عرض  ").display_name == "عرض"


# -- التسجيل في اللوحة ---------------------------------------------------------

def test_register_command_full_flow_with_approval_gate():
    model = _model()
    record, plan = register_command(model, "del tmp.txt", "حذف-مؤقت", at_ms=5_100)
    assert plan.approval_required is True
    assert record.approval.value == "WAITING"
    # التشغيل قبل الموافقة مرفوض داخل اللوحة نفسها (البوابة الحية تبقى هناك).
    from modules.core.loky_command_dashboard import CommandStatus
    with pytest.raises(Exception):
        model.transition(record.command_id, CommandStatus.RUNNING, at_ms=5_200)
    model.grant_approval(record.command_id, at_ms=5_300)
    running = model.transition(record.command_id, CommandStatus.RUNNING, at_ms=5_400)
    assert running.status is CommandStatus.RUNNING


def test_blocked_command_never_reaches_registry():
    model = _model()
    with pytest.raises(BridgeError) as blocked:
        register_command(model, "format c:", "تهيئة-قرص")
    assert blocked.value.reason == "command_blocked"
    assert model.size == 0  # لم يدخل السجل إطلاقًا


def test_register_rejects_invalid_model():
    with pytest.raises(BridgeError) as bad_model:
        register_command("not-a-model", "dir", "عرض")  # type: ignore[arg-type]
    assert bad_model.value.reason == "model_invalid"


# -- الوصف الحتمي ----------------------------------------------------------------

def test_describe_plan_deterministic_arabic():
    safe = describe_plan(plan_registration("dir", "عرض-مجلد"))
    blocked = describe_plan(plan_registration("format c:", "تهيئة-قرص"))
    assert safe == "خطة التسجيل: عرض-مجلد — مستوى آمن — خطورة LOW — بلا موافقة"
    assert blocked == "خطة التسجيل: تهيئة-قرص — محجوب (حرج-محجوب) — تم حظر الأمر لأنه قد يدمّر النظام أو إعدادات الإقلاع أو الأقراص."
    # الحتمية: نفس المدخلات = نفس النص.
    assert safe == describe_plan(plan_registration("dir", "عرض-مجلد"))
    with pytest.raises(BridgeError):
        describe_plan("not-a-plan")  # type: ignore[arg-type]


def test_plan_is_frozen():
    plan = plan_registration("dir", "عرض")
    with pytest.raises(Exception):
        plan.blocked = True  # type: ignore[misc]


# -- توسعات حدية (دفعة تكميلية) ------------------------------------------------

def test_mapping_direct_levels():
    mapping = RiskMapping()
    assert mapping.map("safe") == (RiskLevel.LOW, False)
    assert mapping.map("caution") == (RiskLevel.MEDIUM, True)
    assert mapping.map("destructive") == (RiskLevel.HIGH, True)


def test_register_uses_clock_when_at_ms_omitted():
    from modules.core.loky_command_dashboard import DashboardModel as _DM

    class FixedClock:
        def __init__(self) -> None:
            self.now = 7_777

        def __call__(self) -> int:
            return self.now

    model = _DM(clock_ms=FixedClock())
    record, _plan = register_command(model, "dir", "عرض")
    assert record.submitted_at_ms == 7_777


def test_bridge_limit_below_classifier_limit_still_classifies():
    # 50_000 حرفًا: داخل حد الجسر (100_000) وفوق حد المصنّف (8_000) →
    # المصنّف نفسه يحجزها critical/command-too-long.
    plan = plan_registration("x" * 50_000, "طويل")
    assert plan.blocked is True
    assert plan.reasons == ("level_critical_blocked",)


def test_findings_count_carries_through():
    plan = plan_registration("format c:", "تهيئة")
    assert plan.findings_count >= 1
    safe = plan_registration("dir", "عرض")
    assert safe.findings_count == 0


def test_mapping_rejects_critical_directly():
    with pytest.raises(BridgeError) as not_mappable:
        RiskMapping().map("critical")
    assert not_mappable.value.reason == "level_not_mappable"

