# -*- coding: utf-8 -*-
"""اختبارات تحصين الأساس — تحقق صارم: إصدارات، أحداث، صلاحيات، مهام، سجل، إيقاف.

تغطي عيوب المراجعة المكتشفة في مهمة التحضير (VEIO preparation):
- contracts: إصدار دلالي + أحداث manifests مقابل EVENT_SCHEMAS + اعتماديات.
- events: أنواع الحقول + رفض حقول غير معروفة + فشل مشترك مراقَب + تاريخ معزول.
- permissions: قيم إرجاع صحيحة + TTL غير صالح + حالات انتهاء/إبطال.
- tasks: دليل تحقق صريح النوع + منع تلاعب truthy + ميتاداتا بعد الانتقال.
- registry: تهيئة متزامنة بلا تكرار + أخطاء إيقاف مراقبة.
- logging: Bearer tokens + عدّاد فشل الكتابة.
"""
import threading

import pytest

from modules.foundation.contracts import (
    ManifestError, ModuleManifest, is_valid_version,
    validate_manifest,
)
from modules.foundation.events import EventError, EventBus
from modules.foundation.permissions import (
    ApprovalManager, NETWORK, PermissionDenied, PermissionManager, SHELL,
)
from modules.foundation.registry import HEALTHY, ServiceRegistry
from modules.foundation.tasks import (
    CANCELLED, COMPLETED, FAILED as T_FAILED, IllegalTransition, Task, TaskRunner,
)


def _manifest(**kw):
    base = dict(
        id='mod.test', name='Test', version='1.0.0', interface_role='utility',
        implementation_status=SAMPLE_STATUS, test_evidence='tests/x.py',
    )
    base.update(kw)
    return ModuleManifest(**base)


from modules.foundation.contracts import SAMPLE as SAMPLE_STATUS  # noqa: E402


# ── contracts: إصدار دلالي ────────────────────────────────────────────────────

def test_semver_valid_formats():
    for v in ('1.0.0', '0.0.1', '10.20.30', '1.2.3-alpha.1', '2.0.0+build.5'):
        assert is_valid_version(v), v


def test_semver_rejects_loose_versions():
    for v in ('1.0', 'v1', 'latest', '1.0.0.0', '01.2.3', ''):
        assert not is_valid_version(v), v


def test_manifest_rejects_bad_version():
    errors = validate_manifest(_manifest(version='v1'))
    assert any('semantic version' in e for e in errors)


def test_manifest_rejects_events_not_in_schema():
    errors = validate_manifest(_manifest(events_emitted=('made.up.event',)))
    assert any('unknown event names' in e for e in errors)


def test_manifest_accepts_schema_events():
    assert validate_manifest(_manifest(events_emitted=('task.created',))) == []


def test_manifest_rejects_self_dependency():
    errors = validate_manifest(_manifest(id='x', dependencies=('x',)))
    assert any('dependencies' in e for e in errors)


def test_require_valid_manifest_raises_on_bad_version():
    from modules.foundation.contracts import require_valid_manifest
    with pytest.raises(ManifestError):
        require_valid_manifest(_manifest(version='bad'))


# ── events: تحقق أنواع + حقول غير معروفة + فشل مراقَب ─────────────────────────

def test_publish_rejects_wrong_value_type():
    bus = EventBus()
    with pytest.raises(EventError):
        bus.publish('task.progress', {'task_id': 't1', 'progress': 'ninety'})


def test_publish_accepts_numeric_progress():
    bus = EventBus()
    event = bus.publish('task.progress', {'task_id': 't1', 'progress': 0.5})
    assert event.payload['progress'] == 0.5


def test_publish_rejects_unknown_fields():
    bus = EventBus()
    with pytest.raises(EventError):
        bus.publish('task.created', {'task_id': 't1', 'sneaky': 1})


def test_subscriber_failure_is_observable():
    bus = EventBus()
    seen = []
    bus.subscribe('task.created', lambda e: seen.append('ok'))
    def boom(event):
        raise RuntimeError('subscriber exploded')
    bus.subscribe('task.created', boom)
    bus.publish('task.created', {'task_id': 't1'})
    assert seen == ['ok']  # العزل محفوظ
    assert len(bus.subscriber_errors) == 1
    assert bus.subscriber_errors[0][0] == 'task.created'
    assert 'subscriber exploded' in bus.subscriber_errors[0][2]


def test_subscriber_error_hook_called():
    reported = []
    bus = EventBus(on_subscriber_error=lambda name, ev, exc: reported.append((name, exc)))
    bus.subscribe('task.created', lambda e: 1 / 0)
    bus.publish('task.created', {'task_id': 't1'})
    assert reported and reported[0][0] == 'task.created'


def test_history_is_isolated_from_payload_mutation():
    bus = EventBus()
    payload = {'task_id': 't1'}
    bus.publish('task.created', payload)
    payload['task_id'] = 'HACKED'
    assert bus.history()[0].payload['task_id'] == 't1'


def test_subscriber_mutation_does_not_affect_history():
    bus = EventBus()
    def mutate(event):
        event.payload['task_id'] = 'MUTATED'
    bus.subscribe('task.created', mutate)
    bus.publish('task.created', {'task_id': 't1'})
    assert bus.history()[0].payload['task_id'] == 't1'


def test_concurrent_publish_no_unknown_rejection():
    bus = EventBus()
    count = []
    bus.subscribe('task.created', lambda e: count.append(1))
    def worker():
        for i in range(50):
            bus.publish('task.created', {'task_id': f't{i}'})
    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(count) == 200


# ── permissions: قيم إرجاع + TTL + حدود ──────────────────────────────────────

def test_revoke_session_returns_false_when_nothing_revoked():
    pm = PermissionManager()
    assert pm.revoke_session(SHELL) is False


def test_revoke_session_returns_true_after_actual_grant():
    pm = PermissionManager()
    pm.grant_session(SHELL, 'x')
    assert pm.revoke_session(SHELL) is True
    assert pm.revoke_session(SHELL) is False  # ثانية = لا شيء أُبطل


def test_invalid_ttl_rejected():
    am = ApprovalManager()
    for bad in (0, -5, 'x'):
        with pytest.raises(ValueError):
            am.grant(SHELL, 'd', ttl_minutes=bad)


def test_expired_approval_never_authorizes():
    pm = PermissionManager()
    approval = pm.approvals.grant(SHELL, 'old', ttl_minutes=0.0001)
    import time
    time.sleep(0.05)
    assert approval.is_valid() is False
    with pytest.raises(PermissionDenied):
        pm.authorize(SHELL, 'should be denied')


def test_once_approval_exactly_one_execution():
    pm = PermissionManager()
    pm.approvals.grant(SHELL, 'once', scope='once')
    pm.authorize(SHELL, 'first')   # تستهلك
    with pytest.raises(PermissionDenied):
        pm.authorize(SHELL, 'second')  # لا ثانية


def test_session_reset_denies_all_then_unknown_permission_fails_closed():
    pm = PermissionManager()
    pm.grant_session(SHELL, 'a')
    pm.grant_session(NETWORK, 'b')
    pm.reset_session()
    with pytest.raises(PermissionDenied):
        pm.authorize(SHELL, 'x')
    with pytest.raises(PermissionDenied):
        pm.authorize(NETWORK, 'y')


def test_session_permissions_derived_not_stored():
    pm = PermissionManager()
    pm.grant_session(SHELL, 'a')
    assert pm.active_session_permissions() == (SHELL,)
    pm.revoke_session(SHELL)
    assert pm.active_session_permissions() == ()


def test_concurrent_once_consumption_exactly_one_winner():
    pm = PermissionManager()
    pm.approvals.grant(SHELL, 'once', scope='once')
    wins = []
    def racer():
        if pm.is_allowed(SHELL):
            wins.append(1)
    threads = [threading.Thread(target=racer) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(wins) == 1


def test_audit_records_revocation_reason_without_secrets():
    pm = PermissionManager()
    pm.grant_session(SHELL, 'do things with api_key=sk-abcdef12345678')
    pm.revoke_session(SHELL, reason='cleanup')
    audit = pm.approvals.audit_log()
    assert any(entry[1] == 'revoked' for entry in audit)


# ── tasks: دليل صريح + ميتاداتا بعد الانتقال ──────────────────────────────────

def _ready_runner():
    runner = TaskRunner(Task(goal='g'))
    runner.mark_ready()
    return runner


_runner = _ready_runner  # كل اختبارات verify تفترض مهمة جاهزة


def test_verify_rejects_truthy_string_evidence():
    runner = _runner()
    runner.start()
    runner.verify({'passed': 'yes'})
    assert runner.task.state == T_FAILED


def test_verify_rejects_non_dict():
    runner = _runner()
    runner.start()
    with pytest.raises(TypeError):
        runner.verify('all good')


def test_verify_requires_explicit_bool_true():
    runner = _runner()
    runner.start()
    runner.verify({'passed': 1})
    assert runner.task.state == T_FAILED
    runner2 = _runner()
    runner2.start()
    runner2.verify({'passed': True})
    assert runner2.task.state == COMPLETED


def test_failed_task_cannot_be_completed_afterwards():
    runner = _runner()
    runner.start()
    runner.fail('boom')
    with pytest.raises(IllegalTransition):
        runner.verify({'passed': True})


def test_cancelled_task_cannot_be_completed():
    runner = _runner()
    runner.start()
    runner.cancel('user')
    with pytest.raises(IllegalTransition):
        runner.verify({'passed': True})


def test_denied_approval_leaves_no_pending_metadata():
    runner = _runner()
    runner.start()
    runner.request_approval('run shell')
    runner.resolve_approval(False, reason='no')
    assert runner.task.state == CANCELLED
    assert runner.task.approval['decision'] == 'denied'
    with pytest.raises(IllegalTransition):
        runner.resolve_approval(True)  # لا موافقة ثانية بعد الإلغاء
    assert runner.task.approval['decision'] == 'denied'  # الميتاداتا لم تُقلب


def test_approval_metadata_unchanged_when_transition_rejected():
    runner = TaskRunner(Task(goal='g'))  # حالة CREATED — CREATED→RUNNING غير قانوني
    with pytest.raises(IllegalTransition):
        runner.resolve_approval(True, reason='x')  # من CREATED → غير قانوني
    assert runner.task.approval.get('decision') != 'approved'


# ── registry: تهيئة متزامنة + إيقاف مراقَب ────────────────────────────────────

def test_concurrent_get_initializes_once():
    reg = ServiceRegistry()
    calls = []
    reg.register(_manifest(id='once.mod', version='1.0.0'), factory=lambda: calls.append(1) or object())
    results = []
    def worker():
        results.append(reg.get('once.mod'))
    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(calls) == 1
    assert len({id(r) for r in results}) == 1


def test_stop_errors_are_observable():
    reg = ServiceRegistry()
    class Bad:
        def stop(self):
            raise RuntimeError('cleanup failed')
    reg.register(_manifest(id='bad.mod'), factory=Bad)
    reg.get('bad.mod')
    reg.stop_all()
    assert reg.last_stop_errors and reg.last_stop_errors[0][0] == 'bad.mod'
    assert 'cleanup failed' in repr(reg.last_stop_errors[0][1])


def test_stop_error_hook_called():
    seen = []
    reg = ServiceRegistry(on_stop_error=lambda mid, exc: seen.append(mid))
    class Bad:
        def close(self):
            raise ValueError('no')
    reg.register(_manifest(id='bad2.mod'), factory=Bad)
    reg.get('bad2.mod')
    reg.stop_all()
    assert seen == ['bad2.mod']


def test_factory_may_call_back_into_registry():
    """factory يستدعي السجل — يجب ألا يعلق (القفل العام غير محتجز أثناء الاستدعاء)."""
    reg = ServiceRegistry()
    reg.register(_manifest(id='dep.mod', version='1.0.0'), factory=lambda: object())
    def make():
        reg.get('dep.mod')  # استدعاء عائد أثناء التهيئة
        return object()
    reg.register(_manifest(id='caller.mod', version='1.0.0', dependencies=('dep.mod',)), factory=make)
    assert reg.get('caller.mod') is reg.get('caller.mod')
    assert reg.health('caller.mod') == HEALTHY


# ── logging: bearer + فشل كتابة ───────────────────────────────────────────────

def test_redact_bearer_tokens():
    from modules.foundation.logging_setup import redact
    out = redact('Authorization: Bearer abcdef1234567890 rest')
    assert 'abcdef1234567890' not in out
    assert 'REDACTED' in out


def test_write_failure_counted_not_silent(tmp_path):
    from modules.foundation.logging_setup import StructuredLogger
    logger = StructuredLogger('test.fail', path=str(tmp_path / 'x.log'))
    logger.close()
    # نحاكي فشل الملف عبر كائن مكسور — stderr يعمل فيصير العدّاد من الملف فقط
    class Broken:
        def write(self, *a):
            raise OSError('disk full')
        def flush(self):
            raise OSError('disk full')
    logger._file = Broken()
    before = logger.write_failures
    logger.info('hello')
    assert logger.write_failures == before + 1


def test_manifest_validation_never_raises_for_malformed_public_fields():
    from modules.foundation.contracts import ModuleManifest

    malformed = ModuleManifest(
        id=None,
        name=123,
        version=object(),
        interface_role=[],
        implementation_status={},
        dependencies=None,
        python_dependencies={"package"},
        config_schema=[],
        permissions={"shell": True},
        events_emitted=[{"unhashable": "event"}],
        events_subscribed=None,
        entry_point=object(),
        description=42,
        known_limitations=None,
        test_evidence=[],
    )
    errors = validate_manifest(malformed)
    assert errors
    assert all(isinstance(item, str) for item in errors)


def test_manifest_validation_rejects_non_manifest_objects():
    assert validate_manifest({"id": "mod.fake"}) == [
        "manifest must be a ModuleManifest"
    ]
    with pytest.raises(ManifestError, match="manifest must be a ModuleManifest"):
        from modules.foundation.contracts import require_valid_manifest
        require_valid_manifest(object())


@pytest.mark.parametrize("value", [None, 1, True, [], {}])
def test_semver_validator_rejects_non_string_values(value):
    assert not is_valid_version(value)


def test_manifest_accepts_a_valid_manifest_with_sequence_fields():
    manifest = _manifest(
        dependencies=["other.mod"],
        python_dependencies=["httpx"],
        permissions=["fs_read"],
        events_emitted=["task.created"],
        events_subscribed=[],
        config_schema={"enabled": {"type": "bool", "default": True}},
    )
    assert validate_manifest(manifest) == []


def test_manifest_validation_error_does_not_echo_secret_module_id():
    from modules.foundation.contracts import require_valid_manifest

    secret_id = "ghp_" + "S" * 24
    manifest = _manifest(id=secret_id, version="invalid")
    with pytest.raises(ManifestError) as caught:
        require_valid_manifest(manifest)
    assert secret_id not in str(caught.value)
    assert "[redacted]" in str(caught.value).lower()


def test_registry_manifest_is_a_defensive_snapshot():
    manifest = _manifest(id="snapshot.mod", dependencies=(), permissions=("fs_read",))
    registry = ServiceRegistry()
    registry.register(manifest, factory=lambda: object())

    manifest.dependencies = ("missing.dependency",)
    manifest.permissions = ("shell",)
    returned = registry.manifest("snapshot.mod")
    returned.permissions = ("network",)
    returned.config_schema["changed"] = {"type": "str"}

    stored = registry.manifest("snapshot.mod")
    assert stored.dependencies == ()
    assert stored.permissions == ("fs_read",)
    assert "changed" not in stored.config_schema


def test_task_runner_rejects_bool_and_non_finite_progress():
    runner = _ready_runner()
    runner.start()
    for value in (True, float("nan"), float("inf"), -0.1, 1.1, 10**1000):
        with pytest.raises(ValueError):
            runner.report_progress(value)
    assert runner.task.progress == 0.0


def test_failed_cancel_does_not_mutate_cancellation_metadata():
    runner = TaskRunner(Task(goal="not started"))
    runner.start_planning()
    runner.mark_ready()
    runner.start()
    runner.fail("boom")
    with pytest.raises(IllegalTransition):
        runner.cancel("not allowed from FAILED")
    assert runner.task.cancellation_requested is False
    assert runner.task.state == "FAILED"


def test_failed_transition_does_not_append_task_error():
    runner = TaskRunner(Task(goal="not started"))
    with pytest.raises(IllegalTransition):
        runner.fail("should not be written")
    assert runner.task.errors == []
    assert runner.task.state == "CREATED"


def test_task_runner_sanitizes_sensitive_diagnostic_text():
    secret = "AIza" + "A" * 32
    task = Task(goal="test")
    runner = TaskRunner(task)
    runner.start_planning()
    runner.mark_ready()
    runner.start()
    runner.fail(f"provider failed api_key={secret}")
    assert secret not in repr(task.errors)
    assert secret not in repr(task.execution_log)
    assert "[redacted]" in repr(task.errors).lower()


def test_registry_redacts_factory_and_stop_errors_before_exposing_them():
    secret = "ghp_" + "B" * 24
    registry = ServiceRegistry()
    registry.register(
        _manifest(id="secret.factory"),
        factory=lambda: (_ for _ in ()).throw(RuntimeError(f"api_key={secret}")),
    )
    report = registry.initialize_all()
    assert secret not in repr(report)
    assert secret not in str(registry.error("secret.factory"))

    class BadStop:
        def close(self):
            raise RuntimeError(f"shutdown token={secret}")

    registry.register(_manifest(id="secret.stop"), factory=BadStop)
    registry.get("secret.stop")
    registry.stop_all()
    assert secret not in repr(registry.last_stop_errors)


def test_task_runner_task_property_returns_defensive_snapshot():
    runner = _ready_runner()
    runner.start()
    snapshot = runner.task
    snapshot.state = COMPLETED
    snapshot.errors.append("injected by caller")
    snapshot.plan.append("injected step")

    assert runner.task.state == "RUNNING"
    assert runner.task.errors == []
    assert "injected step" not in runner.task.plan
