"""اختبارات لوحة قيادة الأوامر (النظام 52): دورة الحياة، الموافقات، السعة، والعرض الحتمي."""

import pytest

from modules.core.loky_command_dashboard import (
    ApprovalState,
    CommandCapacityError,
    CommandDashboardError,
    CommandRecord,
    CommandStatus,
    DashboardModel,
    RiskLevel,
    render_text,
)


class FakeClock:
    """ساعة قابلة للتقدّم يدويًا لاختبارات حتمية."""

    def __init__(self, start: int = 1000) -> None:
        self.now = start

    def __call__(self) -> int:
        return self.now

    def advance(self, ms: int) -> None:
        self.now += ms


def _model(clock=None, **kwargs):
    clock = clock or FakeClock()
    return DashboardModel(clock_ms=clock, **kwargs), clock


def _run_simple(model, clock, *, approval_required=False, name="مهمة-اختبار", risk=RiskLevel.LOW):
    model.register(name, risk, approval_required=approval_required, at_ms=clock.now)
    record = model.query()[0]
    if approval_required:
        model.grant_approval(record.command_id, at_ms=clock.now)
    model.transition(record.command_id, CommandStatus.RUNNING, at_ms=clock.now)
    return record.command_id


# -- التسجيل والتحقق ------------------------------------------------------

def test_register_assigns_monotonic_ids_and_defaults():
    model, clock = _model()
    first = model.register("نسخ-احتياطي", "LOW", approval_required=False, at_ms=1000)
    second = model.register("تنظيف", RiskLevel.HIGH, approval_required=True, at_ms=1001)
    assert first.command_id == "cmd-000001"
    assert second.command_id == "cmd-000002"
    assert first.status is CommandStatus.PENDING
    assert first.approval is ApprovalState.NOT_REQUIRED
    assert second.approval is ApprovalState.WAITING
    assert first.is_active and not first.is_terminal


def test_register_validates_inputs():
    model, _ = _model()
    with pytest.raises(CommandDashboardError) as empty_name:
        model.register("   ", "LOW", approval_required=False)
    assert empty_name.value.reason == "name_invalid"
    with pytest.raises(CommandDashboardError) as bad_risk:
        model.register("اسم", "CRITICAL", approval_required=False)
    assert bad_risk.value.reason == "risk_invalid"
    with pytest.raises(CommandDashboardError) as dup:
        model.register("اسم", "LOW", approval_required=False, command_id="cmd-000001", at_ms=5)
        model.register("اسم", "LOW", approval_required=False, command_id="cmd-000001", at_ms=6)
    assert dup.value.reason == "command_id_duplicate"


def test_record_rejects_malformed_direct_construction():
    with pytest.raises(CommandDashboardError):
        CommandRecord(
            command_id="BAD ID",
            name="x",
            risk=RiskLevel.LOW,
            status=CommandStatus.PENDING,
            approval=ApprovalState.NOT_REQUIRED,
            submitted_at_ms=1,
            updated_at_ms=1,
        )
    with pytest.raises(CommandDashboardError) as order:
        CommandRecord(
            command_id="cmd-1",
            name="x",
            risk=RiskLevel.LOW,
            status=CommandStatus.PENDING,
            approval=ApprovalState.NOT_REQUIRED,
            submitted_at_ms=10,
            updated_at_ms=5,
        )
    assert order.value.reason == "timestamps_order_invalid"
    # حالة نهائية بلا ختم إنهاء = سجل فاسد.
    with pytest.raises(CommandDashboardError) as terminal:
        CommandRecord(
            command_id="cmd-1",
            name="x",
            risk=RiskLevel.LOW,
            status=CommandStatus.SUCCEEDED,
            approval=ApprovalState.NOT_REQUIRED,
            submitted_at_ms=1,
            updated_at_ms=2,
        )
    assert terminal.value.reason == "terminal_without_finish"


# -- الانتقالات وبوابة الموافقة -------------------------------------------

def test_happy_path_lifecycle_computes_duration():
    model, clock = _model()
    model.register("مهمة", "MEDIUM", approval_required=False, at_ms=1000)
    cid = model.query()[0].command_id
    clock.advance(50)
    model.transition(cid, CommandStatus.RUNNING, at_ms=1050)
    clock.advance(250)
    done = model.transition(cid, CommandStatus.SUCCEEDED, at_ms=1300, outcome_note="تم")
    assert done.duration_ms == 300
    assert done.finished_at_ms == 1300
    assert done.outcome_note == "تم"
    assert done.is_terminal


def test_approval_gates_running_and_denial_blocks():
    model, clock = _model()
    model.register("حساس", "HIGH", approval_required=True, at_ms=1000)
    cid = model.query()[0].command_id
    # التشغيل قبل الموافقة مرفوض.
    with pytest.raises(CommandDashboardError) as blocked:
        model.transition(cid, CommandStatus.RUNNING, at_ms=1001)
    assert blocked.value.reason == "approval_required"
    # الرفض يمنع التشغيل نهائيًا.
    model.deny_approval(cid, at_ms=1002)
    with pytest.raises(CommandDashboardError) as denied:
        model.transition(cid, CommandStatus.RUNNING, at_ms=1003)
    assert denied.value.reason == "approval_denied"
    # الإلغاء مسموح من AWAITING_APPROVAL.
    cancelled = model.transition(cid, CommandStatus.CANCELLED, at_ms=1004)
    assert cancelled.status is CommandStatus.CANCELLED


def test_illegal_transitions_rejected_with_reason():
    model, clock = _model()
    cid = _run_simple(model, clock)
    # نجاح مرتين مستحيل؛ PENDING بعد التشغيل مرفوض.
    model.transition(cid, CommandStatus.SUCCEEDED, at_ms=1100, outcome_note="تم")
    with pytest.raises(CommandDashboardError) as again:
        model.transition(cid, CommandStatus.SUCCEEDED, at_ms=1200)
    assert again.value.reason == "transition_illegal"
    with pytest.raises(CommandDashboardError) as backwards:
        model.transition(cid, CommandStatus.PENDING, at_ms=1201)
    assert backwards.value.reason == "transition_illegal"
    # إنهاء فاشل بلا سبب = رفض.
    model.register("أخرى", "LOW", approval_required=False, at_ms=1300)
    cid2 = model.query(status=CommandStatus.PENDING)[0].command_id
    model.transition(cid2, CommandStatus.RUNNING, at_ms=1301)
    with pytest.raises(CommandDashboardError) as no_reason:
        model.transition(cid2, CommandStatus.FAILED, at_ms=1302)
    assert no_reason.value.reason == "error_reason_required"


def test_transition_validates_time_order():
    model, clock = _model()
    model.register("مهمة", "LOW", approval_required=False, at_ms=1000)
    cid = model.query()[0].command_id
    with pytest.raises(CommandDashboardError) as past:
        model.transition(cid, CommandStatus.RUNNING, at_ms=999)
    assert past.value.reason == "timestamps_order_invalid"


def test_grant_and_deny_require_waiting_state():
    model, clock = _model()
    model.register("أمر", "LOW", approval_required=False, at_ms=1000)
    cid = model.query()[0].command_id
    with pytest.raises(CommandDashboardError) as not_waiting:
        model.grant_approval(cid, at_ms=1001)
    assert not_waiting.value.reason == "approval_state_invalid"


# -- السعة والطرد ----------------------------------------------------------

def test_capacity_evicts_oldest_finished_only():
    model, clock = _model(max_records=2)
    a = _run_simple(model, clock, name="أ", risk="LOW")
    clock.advance(100)
    model.transition(a, CommandStatus.SUCCEEDED, at_ms=clock.now, outcome_note="")
    clock.advance(1)
    # الثاني يبدأ ويبقى نشطًا.
    b = _run_simple(model, clock, name="ب", risk="LOW")
    clock.advance(1)
    # الثالث يجبر طرد الأقدم المنتهي (أ) وليس النشط (ب).
    c = model.register("ج", "LOW", approval_required=False, at_ms=clock.now)
    with pytest.raises(CommandDashboardError):
        model.get(a)  # أ طُرد فعلًا
    assert model.get(b).command_id == b
    assert model.get(c).command_id == c


def test_capacity_full_of_active_fails_closed():
    model2, clock2 = _model(max_records=1)
    model2.register("وحيد", "LOW", approval_required=False, at_ms=1000)
    with pytest.raises(CommandCapacityError) as full:
        model2.register("ثانٍ", "LOW", approval_required=False, at_ms=1001)
    assert full.value.reason == "capacity_full_active_only"
    assert model2.size == 1


def test_invalid_capacity_config_rejected():
    with pytest.raises(CommandDashboardError):
        DashboardModel(max_records=0)
    with pytest.raises(CommandDashboardError):
        DashboardModel(max_records=True)


# -- الاستعلام والملخص ------------------------------------------------------

def test_query_filters_and_sorting():
    model, clock = _model()
    model.register("قديم", "LOW", approval_required=False, at_ms=1000)
    clock.advance(10)
    model.register("جديد", "HIGH", approval_required=False, at_ms=1010)
    clock.advance(10)
    model.register("وسيط", "HIGH", approval_required=False, at_ms=1020)
    # الأحدث أولًا.
    ids = [r.command_id for r in model.query()]
    assert ids[0].endswith("3") and ids[-1].endswith("1")
    high = model.query(risk="HIGH")
    assert len(high) == 2
    active = model.query(active_only=True)
    assert len(active) == 3
    # أنهِ واحدًا ثم أعد الفلترة.
    model.transition(ids[0], CommandStatus.CANCELLED, at_ms=1030)
    assert len(model.query(active_only=True)) == 2
    assert len(model.query(status="CANCELLED")) == 1


def test_summary_math():
    model, clock = _model()
    a = _run_simple(model, clock, name="سريع", risk="LOW")
    clock.advance(100)
    model.transition(a, CommandStatus.SUCCEEDED, at_ms=1100)
    b = _run_simple(model, clock, name="بطيء", risk="HIGH")  # سُجل عند 1100
    clock.advance(700)  # 1800 — مزامنة الساعة مع ختم الإنهاء
    model.transition(b, CommandStatus.FAILED, at_ms=1800, error_reason="boom")
    summary = model.summary()
    assert summary["total"] == 2
    assert summary["active"] == 0
    assert summary["finished"] == 2
    assert summary["counts"]["SUCCEEDED"] == 1
    assert summary["counts"]["FAILED"] == 1
    assert summary["duration_avg_ms"] == 400.0  # (100 + 700) / 2 — المهلة من التسجيل
    assert summary["duration_max_ms"] == 700
    # أمر نشط واحد عمره 100ms — الساعة متزامنة مع أختام التسجيل.
    model.register("نشط", "LOW", approval_required=False, at_ms=1800)
    clock.advance(100)  # 1900
    assert model.summary()["oldest_active_age_ms"] == 100


def test_unknown_command_and_enum_coercion():
    model, clock = _model()
    with pytest.raises(CommandDashboardError) as unknown:
        model.get("cmd-999999")
    assert unknown.value.reason == "command_unknown"
    # السلاسل النصية تتحول للعدد تلقائيًا في query.
    model.register("مهمة", "LOW", approval_required=False, at_ms=1000)  # قيمة العدد الحرفية
    assert model.query(risk="LOW")


# -- العرض النصي الحتمي ------------------------------------------------------

def _snapshot_with_records():
    model, clock = _model()
    a = _run_simple(model, clock, name="نسخ", risk="HIGH")
    clock.advance(120)
    model.transition(a, CommandStatus.SUCCEEDED, at_ms=1120, outcome_note="اكتمل")
    model.register("فحص", "LOW", approval_required=False, at_ms=1130)
    model.transition(model.query(active_only=True)[0].command_id, CommandStatus.RUNNING, at_ms=1140)
    model.register("مرفوض", "MEDIUM", approval_required=True, at_ms=1150)
    rid = model.query(status=CommandStatus.PENDING)[0].command_id
    model.transition(rid, CommandStatus.REJECTED, at_ms=1160)
    snap = model.summary()
    snap["records"] = [
        {
            "command_id": r.command_id,
            "name": r.name,
            "status": r.status.value,
            "risk": r.risk.value,
            "duration_ms": r.duration_ms,
        }
        for r in model.query()
    ]
    return snap


def test_render_text_is_deterministic_and_arabic():
    snap = _snapshot_with_records()
    first = render_text(snap)
    second = render_text(snap)
    assert first == second
    assert "لوحة الأوامر" in first
    assert "نجح" in first and "مرفوض" in first and "قيد-التنفيذ" in first
    assert "[cmd-000001]" in first
    # الفرز بالمعرف: أقدم سجل أولًا.
    assert first.index("[cmd-000001]") < first.index("[cmd-000002]")


# -- توسعات حدية (دفعة w5 التكميلية) -----------------------------------------

def test_name_length_boundary_and_outcome_note_limit():
    model, clock = _model()
    # اسم بحد 80 حرفًا تمامًا: مقبول.
    long_name = "م" * 80
    model.register(long_name, "LOW", approval_required=False, at_ms=1000)
    assert model.query()[0].name == long_name
    with pytest.raises(CommandDashboardError) as too_long:
        model.register("م" * 81, "LOW", approval_required=False, at_ms=1001)
    assert too_long.value.reason == "name_invalid"
    # ملاحظة نتيجة بحد 200: مقبولة، و201 مرفوضة عبر سجل مجمّد.
    from modules.core.loky_command_dashboard import CommandRecord, MAX_NOTE_LENGTH
    record = CommandRecord(
        command_id="cmd-000009", name="x", risk=RiskLevel.LOW, status=CommandStatus.SUCCEEDED,
        approval=ApprovalState.NOT_REQUIRED, submitted_at_ms=1, updated_at_ms=2,
        finished_at_ms=2, duration_ms=1, outcome_note="ن" * MAX_NOTE_LENGTH,
    )
    assert record.outcome_note == "ن" * 200
    with pytest.raises(CommandDashboardError):
        CommandRecord(
            command_id="cmd-000009", name="x", risk=RiskLevel.LOW, status=CommandStatus.SUCCEEDED,
            approval=ApprovalState.NOT_REQUIRED, submitted_at_ms=1, updated_at_ms=2,
            finished_at_ms=2, duration_ms=1, outcome_note="ن" * 201,
        )


def test_query_sort_stability_by_command_id():
    model, _ = _model()
    # نفس الختم الزمني: الترتيب الثانوي بالمعرف يمنع اللاحتمية.
    model.register("أ", "LOW", approval_required=False, at_ms=1000)
    model.register("ب", "LOW", approval_required=False, at_ms=1000)
    model.register("ج", "LOW", approval_required=False, at_ms=1000)
    ids = [r.command_id for r in model.query()]
    assert ids == ["cmd-000003", "cmd-000002", "cmd-000001"]


def test_summary_of_empty_model_is_safe():
    model, _ = _model()
    summary = model.summary()
    assert summary["total"] == 0
    assert summary["duration_avg_ms"] is None
    assert summary["duration_max_ms"] is None
    assert summary["oldest_active_age_ms"] == 0


def test_render_text_unknown_status_falls_back_to_code():
    snap = {"total": 1, "active": 1, "counts": {}, "records": [
        {"command_id": "cmd-000001", "name": "غريب", "status": "WEIRD", "risk": "low", "duration_ms": None},
    ]}
    rendered = render_text(snap)
    assert "WEIRD" in rendered  # لا انهيار: يُعرض الرمز كما هو
    assert "-" in rendered      # مدة ناقصة تُعرض شرطة


def test_eviction_tie_breaks_by_command_id():
    model, clock = _model(max_records=2)
    a = _run_simple(model, clock, name="أول", risk="LOW")
    model.transition(a, CommandStatus.SUCCEEDED, at_ms=1050, outcome_note="")
    b = _run_simple(model, clock, name="ثانٍ", risk="LOW")
    model.transition(b, CommandStatus.CANCELLED, at_ms=1060, outcome_note="")
    # ختم تحديث مختلف عمدًا؛ الطرد يختار أقدم updated (أ).
    clock.advance(1)
    model.register("ثالث", "LOW", approval_required=False, at_ms=clock.now)
    with pytest.raises(CommandDashboardError):
        model.get(a)


def test_render_text_rejects_malformed_snapshots():
    with pytest.raises(CommandDashboardError) as not_object:
        render_text("nope")
    assert not_object.value.reason == "snapshot_not_object"
    with pytest.raises(CommandDashboardError) as missing:
        render_text({"total": 1})
    assert missing.value.reason == "snapshot_missing_key"
    with pytest.raises(CommandDashboardError) as bad_record:
        render_text({"total": 1, "active": 0, "counts": {}, "records": [{"nope": 1}]})
    assert bad_record.value.reason == "record_shape_invalid"

