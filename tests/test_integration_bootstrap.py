# -*- coding: utf-8 -*-
"""اختبارات تكامل الأساس مع التطبيق الحقيقي + سيناريوهات الأمن التسعة (PART 6).

ما تُثبته هذه الاختبارات:
- AppFoundation يسجّل الموجّه المُمرَّر **كما هو** (لا نسخة ثانية).
- المهايئات تعمل ولا تكتب ملفات (ذاكرة السياق ≠ ذاكرة طويلة الأمد).
- `message.failed` موجود في مخططات الأحداث.
- جسر Qt يوصل الحدث عبر signal (headless بـQCoreApplication).
- سيناريوهات الأمن التسعة على البوابة المركزية (fail-closed).
- luna_gate without a configured gate: agent/remote/background origins are DENIED (fail-closed); direct user origin passes.
- حمايات مصدر main.py للحقن الجراحي.

ممنوع Qt widgets هنا — QCoreApplication فقط.
"""
import ast
import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'modules' / 'core'))

from modules.foundation.events import EVENT_SCHEMAS
from modules.foundation.permissions import (
    APPROVAL_REQUIRED, PermissionDenied, PermissionManager,
)
from modules.integration import (
    AppFoundation, ContextMemoryAdapter, ExecutionGate, RouterAdapter,
)
import luna_gate


# ---------------------------------------------------------------------------
# أدوات مساعدة
# ---------------------------------------------------------------------------

class StubRouter:
    """موجّه وهمي — ليس ModelRouter الحقيقي (لا مفاتيح ولا شبكة هنا)."""

    provider = 'stub'

    def __init__(self):
        self.calls = 0

    def complete(self, messages, **kwargs):
        self.calls += 1
        return {'ok': True}

    def status(self):
        return {'provider': 'stub'}

    def is_ready(self, purpose=None):
        return True


class RecordingAudit:
    def __init__(self):
        self.entries = []

    def __call__(self, action, details):
        self.entries.append((action, details))


# NOTE: the per-module autouse luna_gate reset fixture was centralized in
# tests/conftest.py (_luna_gate_isolated).


def _make_foundation():
    router = StubRouter()
    foundation = AppFoundation()
    foundation.initialize(model_router=router, context_memory_fn=lambda conv, q='', **kw: conv)
    return foundation, router


def _denied_call_counter(gate):
    """يفعّل API وهمي فقط إن سمحت البوابة — يُثبت أن الرفض يمنع الاستدعاء."""
    calls = []

    def protected_action(permission='shell', description='test action', origin='agent'):
        gate.require(permission, description, origin=origin)
        calls.append(1)
        return 'executed'

    return protected_action, calls


# ---------------------------------------------------------------------------
# التسجيل الحقيقي — لا نسخة ثانية
# ---------------------------------------------------------------------------

class TestBootstrapRegistration:
    def test_registers_router_without_duplicate(self):
        foundation, router = _make_foundation()
        service = foundation.service('luna.model_router')
        assert service is not None
        assert isinstance(service, RouterAdapter)
        # نفس الكائن المُمرَّر — لا موجّه ثانٍ بأي شكل
        assert service._router is router
        foundation.shutdown()

    def test_registered_router_completes_through_adapter(self):
        foundation, router = _make_foundation()
        service = foundation.service('luna.model_router')
        assert service.complete([{'role': 'user', 'content': 'hi'}]) == {'ok': True}
        assert router.calls == 1  # استُدعي الموجّه الحقيقي المُمرَّر فقط
        assert service.provider == 'stub'
        foundation.shutdown()

    def test_context_memory_adapter_retrieves_only(self):
        foundation, _ = _make_foundation()
        service = foundation.service('luna.dialog_memory')
        assert isinstance(service, ContextMemoryAdapter)
        conversation = [{'role': 'user', 'content': 'مرحبا'}]
        result = service.build(conversation, 'سؤال')
        assert result is conversation  # استرجاع شفاف — لا تحويل ولا تخزين
        foundation.shutdown()

    def test_context_memory_adapter_writes_no_files(self, tmp_path):
        """الذاكرة مهايئ استرجاع فقط — لا تكتب أي ملف (JSON قائم لا يُلمس)."""
        before = sorted(p.name for p in tmp_path.iterdir())
        adapter = ContextMemoryAdapter(lambda conv, q='', **kw: conv)
        adapter.build([{'role': 'user', 'content': 'x'}], 'q')
        after = sorted(p.name for p in tmp_path.iterdir())
        assert before == after

    def test_shutdown_returns_stop_errors(self):
        foundation, _ = _make_foundation()
        assert foundation.is_initialized()
        errors = foundation.shutdown()
        assert errors == []
        assert not foundation.is_initialized()

    def test_message_failed_schema_exists(self):
        assert 'message.failed' in EVENT_SCHEMAS
        assert EVENT_SCHEMAS['message.failed'] == {'conversation_id', 'message_id', 'error'}

    def test_foundation_bus_publishes_message_failed(self):
        foundation, _ = _make_foundation()
        received = []
        foundation.bus.subscribe('message.failed', lambda e: received.append(e))
        foundation.bus.publish('message.failed', {
            'conversation_id': 'session:abc', 'message_id': 'm1', 'error': 'boom'})
        assert len(received) == 1
        assert received[0].payload['error'] == 'boom'
        foundation.shutdown()


# ---------------------------------------------------------------------------
# جسر Qt — توصيل الحدث عبر signal (headless)
# ---------------------------------------------------------------------------

class TestQtBridge:
    def test_event_reaches_qt_receiver_via_signal(self, qtcore_app):
        from modules.integration import QtEventBridge
        if QtEventBridge is None:
            pytest.skip('QtEventBridge غير متاح في بيئة بلا مكتبات Qt النظام')
        bridge = QtEventBridge(qtcore_app.bus)
        received = []
        bridge.event_received.connect(lambda ev: received.append(ev))
        qtcore_app.bus.publish('task.completed', {'task_id': 't1'})
        assert len(received) == 1
        assert received[0].name == 'task.completed'
        assert bridge.received_count == 1
        bridge.shutdown()
        # بعد الإيقاف: لا مزيد من التوصيل
        qtcore_app.bus.publish('task.completed', {'task_id': 't2'})
        assert bridge.received_count == 1


@pytest.fixture
def qtcore_app():
    """QCoreApplication بأساس مُهيأ — بدون أي نوافذ (تُتخطى في البيئات بلا Qt)."""
    try:
        from PySide6.QtWidgets import QApplication
    except Exception:
        QApplication = None
    # فضّل QApplication: تثبيت QCoreApplication عالميًا يمنع أي اختبار نوافذ
    # لاحق في نفس العملية من إنشاء QApplication حقيقية.
    if QApplication is not None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        if QApplication.instance() is None:
            try:
                QApplication([])
            except Exception:
                pass
        if QApplication.instance() is not None:
            foundation, _ = _make_foundation()
            yield foundation
            foundation.shutdown()
            return
    try:
        from PySide6.QtCore import QCoreApplication
    except Exception:
        pytest.skip('PySide6 غير قابل للاستيراد في هذه البيئة (بلا libglib)')
    QCoreApplication.instance() or QCoreApplication([])
    foundation, _ = _make_foundation()
    yield foundation
    foundation.shutdown()


# ---------------------------------------------------------------------------
# سيناريوهات الأمن التسعة — ExecutionGate fail-closed
# ---------------------------------------------------------------------------

class TestSecurityScenarios:
    """9 سيناريوهات إلزامية: كل فعل محمي يمر عبر البوابة قبل أي أثر جانبي."""

    def test_1_no_approval_denied(self):
        gate = ExecutionGate(PermissionManager(), audit=RecordingAudit())
        action, calls = _denied_call_counter(gate)
        with pytest.raises(PermissionDenied):
            action('shell', 'rm command', origin='agent')
        assert calls == []  # لا أثر جانبي

    def test_2_denial_never_calls_underlying_api(self):
        gate = ExecutionGate(PermissionManager())
        action, calls = _denied_call_counter(gate)
        for permission in sorted(APPROVAL_REQUIRED):
            with pytest.raises(PermissionDenied):
                action(permission, 'x', origin='agent')
        assert calls == []  # API وهمي لم يُستدعَ إطلاقًا

    def test_3_once_approval_exactly_one_execution(self):
        manager = PermissionManager()
        gate = ExecutionGate(manager)
        action, calls = _denied_call_counter(gate)
        manager.approvals.grant('shell', 'once ok', scope='once')
        assert action('shell', 'cmd', origin='agent') == 'executed'
        with pytest.raises(PermissionDenied):  # الاستهلاك الثاني مرفوض
            action('shell', 'cmd', origin='agent')
        assert calls == [1]  # تنفيذ واحد بالضبط

    def test_once_approval_is_bound_to_exact_network_operation(self):
        manager = PermissionManager()
        gate = ExecutionGate(manager)
        action, calls = _denied_call_counter(gate)
        expected = "MCP server context7: tools/list"
        manager.approvals.grant("network", expected, scope="once", bind_description=True)

        with pytest.raises(PermissionDenied):
            action("network", "MCP server graphify: tools/list", origin="agent")
        assert action("network", expected, origin="agent") == "executed"
        with pytest.raises(PermissionDenied):
            action("network", expected, origin="agent")
        assert calls == [1]


    def test_4_expired_approval_denied(self):
        manager = PermissionManager()
        gate = ExecutionGate(manager)
        manager.approvals.grant('shell', 'expiring', ttl_minutes=0.001)  # 60ms
        import time
        time.sleep(0.12)
        action, calls = _denied_call_counter(gate)
        with pytest.raises(PermissionDenied):
            action('shell', 'cmd', origin='agent')
        assert calls == []

    def test_5_revoked_approval_denied(self):
        manager = PermissionManager()
        gate = ExecutionGate(manager)
        approval = manager.approvals.grant('shell', 'will revoke')
        assert manager.approvals.revoke(approval.id, 'user changed mind') is True
        action, calls = _denied_call_counter(gate)
        with pytest.raises(PermissionDenied):
            action('shell', 'cmd', origin='agent')
        assert calls == []

    def test_6_session_reset_denies_all(self):
        manager = PermissionManager()
        gate = ExecutionGate(manager)
        for permission in sorted(APPROVAL_REQUIRED):
            manager.grant_session(permission, 'session grant')
        manager.reset_session()
        action, calls = _denied_call_counter(gate)
        for permission in sorted(APPROVAL_REQUIRED):
            with pytest.raises(PermissionDenied):
                action(permission, 'x', origin='agent')
        assert calls == []

    def test_7_confirmation_token_cannot_bypass_central_gate(self):
        """رمز تأكيد محلي (هيوريستيكا الوكيل) لا يُخوِّل شيئًا — البوابة هي المصدر الوحيد."""
        gate = ExecutionGate(PermissionManager())
        action, calls = _denied_call_counter(gate)
        fake_token = {'confirmed': True, 'risk': 'low', 'user_said_yes': True}
        assert fake_token['confirmed'] is True  # رمز التأكيد موجود...
        with pytest.raises(PermissionDenied):  # ...ولا يمنح إذنًا
            action('shell', 'cmd', origin='agent')
        assert calls == []

    def test_8_emergency_stop_effective(self):
        manager = PermissionManager()
        gate = ExecutionGate(manager)
        manager.approvals.grant('shell', 'valid approval')
        gate.set_emergency_stop(True)
        # حتى مع موافقة حية: الإيقاف الطارئ يمنع فورًا
        assert gate.check('shell', 'cmd', origin='agent') is False
        with pytest.raises(PermissionDenied):
            gate.require('shell', 'cmd', origin='agent')
        gate.set_emergency_stop(False)
        assert gate.check('shell', 'cmd', origin='agent') is True

    def test_9_permission_failures_audited_without_secrets(self):
        audit = RecordingAudit()
        manager = PermissionManager()
        gate = ExecutionGate(manager, audit=audit)
        secret = 'sk-live-SECRET-KEY-1234567890'
        with pytest.raises(PermissionDenied):
            gate.require('shell', f'run with token {secret}', origin='agent')
        assert len(audit.entries) == 1
        action_name, details = audit.entries[0]
        assert action_name == 'shell'
        assert secret not in details  # الأسرار لا تصل التدقيق
        assert 'SECRET' not in details

    def test_unknown_permission_fail_closed(self):
        gate = ExecutionGate(PermissionManager())
        assert gate.check('not_a_permission', '', origin='agent') is False
        with pytest.raises(PermissionDenied):
            gate.require('not_a_permission', '', origin='agent')

    def test_gate_exception_fail_closed(self):
        """أي استثناء أثناء التحقق = رفض (لا صمت أمني)."""
        class ExplodingManager(PermissionManager):
            def is_allowed(self, permission, description=None):
                raise RuntimeError('storage failure')

        gate = ExecutionGate(ExplodingManager())
        assert gate.check('shell', 'cmd', origin='agent') is False

    def test_low_risk_user_origin_follows_policy(self):
        """أصل-المستخدم للمستويات المنخفضة = مسموح وفق السياسة الموثقة (لا تغيير سلوك)."""
        gate = ExecutionGate(PermissionManager())
        low_risk = [p for p in APPROVAL_REQUIRED.symmetric_difference(
            {'fs_write', 'memory_write', 'shell', 'app_control', 'browser', 'network'})]
        # المستويات غير المطلوبة للموافقة تمر لأصل-المستخدم
        assert gate.check('fs_read', 'open file', origin='user') is True

    def test_high_risk_agent_origin_requires_live_approval(self):
        gate = ExecutionGate(PermissionManager())
        for permission in ('shell', 'fs_write', 'app_control'):
            assert gate.check(permission, 'x', origin='agent') is False
        gate.permissions.grant_session('shell', 'live approval')
        assert gate.check('shell', 'x', origin='agent') is True
        assert gate.check('fs_write', 'x', origin='agent') is False


# ---------------------------------------------------------------------------
# luna_gate — جسر وحدات core
# ---------------------------------------------------------------------------

class TestLunaGate:
    def test_unconfigured_gate_rejects_agent_origin(self):
        assert luna_gate.gate() is None
        with pytest.raises(PermissionDenied):
            luna_gate.require('shell', 'cmd', origin='agent')

    def test_unconfigured_gate_passes_user_origin(self):
        """بلا بوابة: أصل-المستخدم يمرر (السلوك القائم موثق — لا تغيير هذه المرحلة)."""
        assert luna_gate.allow('fs_read', 'open', origin='user') is True

    def test_configured_gate_enforces_central_policy(self):
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        with pytest.raises(PermissionDenied):
            luna_gate.require('shell', 'cmd', origin='agent')
        gate.permissions.grant_session('shell', 'ok')
        assert luna_gate.allow('shell', 'cmd', origin='agent') is True

    def test_agent_shell_branch_protected_in_source(self):
        """حماية مصدر: فرع shell في الوكيل يستدعي البوابة قبل subprocess."""
        source = Path('modules/core/agents/loky_computer_agent.py').read_text(encoding='utf-8')
        require_pos = source.find('luna_gate.require("shell", cmd, origin="agent")')
        subprocess_pos = source.find('subprocess.run(cmd, shell=True')
        assert require_pos != -1, 'بوابة shell مفقودة من الوكيل'
        assert subprocess_pos != -1
        assert require_pos < subprocess_pos, 'البوابة يجب أن تسبق التنفيذ'
        assert 'from modules.foundation.permissions import PermissionDenied' in source


# ---------------------------------------------------------------------------
# حمايات مصدر main.py — الحقن الجراحي موجود وصلحيح
# ---------------------------------------------------------------------------

MAIN_SOURCE = Path('main.py').read_text(encoding='utf-8')


class TestMainSourceProtections:
    def _tree(self):
        return ast.parse(MAIN_SOURCE)

    def test_foundation_ownership_model(self):
        # FOUNDATION must remain the legacy LOKYFoundation; APP_FOUNDATION is the
        # separate integration layer. The pre-repair wrong assignment is forbidden.
        assert not any(l.strip() == 'FOUNDATION = AppFoundation()' for l in MAIN_SOURCE.splitlines())
        assert 'APP_FOUNDATION = AppFoundation()' in MAIN_SOURCE
        assert 'APP_FOUNDATION.initialize(' in MAIN_SOURCE
        assert 'model_router=MODEL_ROUTER' in MAIN_SOURCE
        assert 'settings_owner=PARTIAL_FEATURES' in MAIN_SOURCE
        assert '_EXECUTION_GATE = APP_FOUNDATION.create_execution_gate(audit=_gate_audit)' in MAIN_SOURCE
        # Failure of the integration layer disables APP_FOUNDATION only - the
        # legacy foundation is never replaced with None.
        assert 'APP_FOUNDATION = None' in MAIN_SOURCE
        assert not any(l.strip() == 'FOUNDATION = None' for l in MAIN_SOURCE.splitlines())
        # The chat system prompt keeps using the legacy foundation API.
        assert 'FOUNDATION.system_guidance(' in MAIN_SOURCE
        # Integration events publish through APP_FOUNDATION, not the legacy object.
        assert "APP_FOUNDATION.bus.publish" in MAIN_SOURCE
        assert not any("FOUNDATION.bus.publish" in l and "APP_FOUNDATION.bus.publish" not in l for l in MAIN_SOURCE.splitlines())
    def test_real_router_registered_not_duplicated(self):
        # الموجّه الحقيقي يُمرَّر كما هو — لا استدعاء ModelRouter ثانٍ عند التسجيل
        assert 'model_router=MODEL_ROUTER,' in MAIN_SOURCE
        assert 'context_memory_fn=build_model_context,' in MAIN_SOURCE
        assert 'from modules.integration import AppFoundation' in MAIN_SOURCE
        assert '_assert_shared_runtime(' in MAIN_SOURCE
        assert 'context_adapter=APP_FOUNDATION.service(\'luna.dialog_memory\')' in MAIN_SOURCE

    def test_luna_gate_configured_in_main(self):
        assert 'luna_gate.configure(_EXECUTION_GATE)' in MAIN_SOURCE

    def test_origin_session_captured_before_worker_start(self):
        assert "_ORIGIN_CHAT_REQUEST['sid'] = str(active_session().get('id', '') or '')" in MAIN_SOURCE
        capture_pos = MAIN_SOURCE.find("_ORIGIN_CHAT_REQUEST['sid'] = str(active_session()")
        worker_pos = MAIN_SOURCE.find('worker = AIWorker(')
        assert 0 < capture_pos < worker_pos, 'التقاط الجلسة يجب أن يسبق بدء العامل'

    def test_message_completed_published_on_reply(self):
        assert "_publish_foundation_event('message.completed'" in MAIN_SOURCE
        assert "_publish_foundation_event('memory.updated'" in MAIN_SOURCE

    def test_message_failed_published_on_error(self):
        assert "_publish_foundation_event('message.failed'" in MAIN_SOURCE
        failed_pos = MAIN_SOURCE.find("def on_ai_error(error):")
        publish_pos = MAIN_SOURCE.find("_publish_foundation_event('message.failed'")
        assert 0 < failed_pos < publish_pos

    def test_emergency_stop_synced_with_gate(self):
        assert '_EXECUTION_GATE.set_emergency_stop(bool(LOK.emergency_stopped))' in MAIN_SOURCE

    def test_qt_bridge_created_after_app(self):
        # The Qt bridge subscribes to the INTEGRATION event bus (APP_FOUNDATION),
        # not the legacy foundation bus.
        assert 'QtEventBridge(APP_FOUNDATION.bus)' in MAIN_SOURCE
        assert not any(l.strip().startswith('QtEventBridge(FOUNDATION.bus') for l in MAIN_SOURCE.splitlines())
        app_pos = MAIN_SOURCE.find('app = QApplication(sys.argv)')
        bridge_pos = MAIN_SOURCE.find('QtEventBridge(APP_FOUNDATION.bus)')
        assert 0 < app_pos < bridge_pos, 'bridge must be created after QApplication'
        # The bridge must be shut down on quit (lifecycle cleanup).
        assert '_shutdown_integration_layer' in MAIN_SOURCE
        assert '_FOUNDATION_BRIDGE.shutdown()' in MAIN_SOURCE
    def test_no_fake_streaming_delta(self):
        """message.delta لا يُنشر — streaming غير منفذ (وثّق صراحة)."""
        assert not any("_publish_foundation_event('message.delta'" in l for l in MAIN_SOURCE.splitlines())
        assert not any("bus.publish('message.delta'" in l for l in MAIN_SOURCE.splitlines())

    def test_main_parses(self):
        ast.parse(MAIN_SOURCE)  # لا كسر للصياغة


# ---------------------------------------------------------------------------
# PcRemote — رموز التأكيد المحلية لا تتجاوز البوابة المركزية
# ---------------------------------------------------------------------------

class _PcFakeApi:
    """API وهمي لـ PcRemote — يسجل الاستدعاءات فقط (لا أفعال حقيقية)."""

    def __init__(self):
        self.calls = []

    def power(self, kind):
        self.calls.append(('power', kind))

    def launch_app(self, name):
        self.calls.append(('app', name))
        return True, 'opened'

    def open_url(self, url):
        self.calls.append(('url', url))


class TestPcRemoteCentralGate:
    def _remote(self):
        from loky_pc_remote import PcRemote
        remote = PcRemote(api=_PcFakeApi(), roots=[tempfile.gettempdir()])
        return remote

    def test_require_configured_fail_closed_without_gate(self):
        # fail-closed: بلا بوابة مركزية، أصل-الوكيل/عن-بعد/الخلفي يُرفض؛
        # أصل-المستخدم المباشر فقط يمرر (البوابات القائمة في الواجهة لم تتغير).
        assert luna_gate.gate() is None
        with pytest.raises(PermissionDenied):
            luna_gate.require_configured('shell', 'x', origin='agent')
        with pytest.raises(PermissionDenied):
            luna_gate.require_configured('shell', 'x', origin='remote_user')
        with pytest.raises(PermissionDenied):
            luna_gate.require_configured('shell', 'x', origin='background')
        luna_gate.require_configured('shell', 'x', origin='user')  # مباشر فقط
    def test_require_configured_enforces_with_gate(self):
        luna_gate.configure(ExecutionGate(PermissionManager()))
        with pytest.raises(PermissionDenied):
            luna_gate.require_configured('shell', 'x', origin='agent')

    def test_valid_token_denied_by_central_gate(self):
        """رمز تأكيد محلي صالح لا يتجاوز البوابة المركزية (سيناريو 7 على PcRemote)."""
        remote = self._remote()
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        # أول نداء: يصدر توكن محلي صالح (لا يستهلك شيئًا مركزيًا).
        first = remote.run('shutdown', confirm_token='')
        assert first.get('needs_confirm') is True and first.get('token')
        # ثاني نداء بالتوكن الصالح: البوابة المركزية ترفض — التوكن لا يتجاوزها.
        result = remote.run('shutdown', confirm_token=first['token'])
        assert result['ok'] is False
        assert 'DENIED by central permissions' in result['message']
        assert remote.api.calls == []  # api.power لم يُستدعَ أبدًا

    def test_central_once_approval_with_token_executes_once(self):
        remote = self._remote()
        gate = ExecutionGate(remote_permissions())  # بوابة بمدير صلاحيات حقيقي
        luna_gate.configure(gate)
        gate.permissions.approvals.grant('app_control', 'once ok', scope='once')
        first = remote.run('shutdown', confirm_token='')
        assert first.get('needs_confirm') is True
        result = remote.run('shutdown', confirm_token=first['token'])
        assert result['ok'] is True
        assert remote.api.calls == [('power', 'shutdown')]
        # مرة واحدة: التوكن استُهلك + الموافقة المركزية استُهلكت
        again = remote.run('shutdown', confirm_token=first['token'])
        assert again.get('needs_confirm') is True  # توكن جديد مطلوب

    def test_unconfigured_gate_denies_remote_power_even_with_valid_token(self):
        """fail-closed: بلا بوابة مركزية، رمز التأكيد المحلي وحده لا يُصدر إذنًا أبدًا."""
        remote = self._remote()
        assert luna_gate.gate() is None
        first = remote.run('shutdown', confirm_token='')
        assert first.get('needs_confirm') is True and first.get('token')
        result = remote.run('shutdown', confirm_token=first['token'])
        assert result['ok'] is False
        assert 'DENIED by central permissions' in result['message']
        assert remote.api.calls == []  # api.power لم يُستدعَ أبدًا
    def test_revoke_then_token_denied(self):
        """موافقة مُبطلة بعد منحها = رمز محلي صالح لا ينفّذ (سيناريو 5)."""
        remote = self._remote()
        gate = ExecutionGate(remote_permissions())
        luna_gate.configure(gate)
        approval = gate.permissions.approvals.grant('app_control', 'will revoke', scope='session')
        gate.permissions.approvals.revoke(approval.id, 'owner revoked')
        first = remote.run('shutdown', confirm_token='')
        result = remote.run('shutdown', confirm_token=first['token'])
        assert result['ok'] is False
        assert 'DENIED' in result['message']
        assert remote.api.calls == []


def remote_permissions():
    from modules.foundation.permissions import PermissionManager as _PM
    return _PM()
