# -*- coding: utf-8 -*-
"""VEIO post-merge critical repair - regression tests.

What these tests prove:
- Foundation ownership: the legacy LOKYFoundation keeps its real APIs
  (system_guidance / catalog_report / status_report / memory.add / memory.search),
  and AppFoundation is a separate integration object.
- The legacy UI permission gates sync into the central PermissionManager
  (one authoritative decision system, no second conflicting store).
- PcRemote fail-closed matrix: without a configured central gate, protected
  actions are DENIED and the underlying API is never called; a valid local
  confirmation token never substitutes central authorization.
- SessionReplayer central gating: replayed open_app/open_url are authorized
  centrally at the actual execution point (agent-origin, fail-closed); denial,
  revocation, expiry, and emergency stop never reach launch_app/webbrowser.open.
- Qt event bridge lifecycle: shutdown unsubscribes from the EventBus.
- Integration initialization failure never invalidates the legacy foundation.

No real system operations are performed - all PcRemote APIs are fakes.
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'modules' / 'core'))

from modules.foundation.permissions import (
    PermissionDenied, PermissionManager,
)
from modules.integration import ExecutionGate
try:
    import PySide6.QtCore  # noqa: F401
    _HAVE_QT = True
except Exception:  # ImportError / missing system libs (libglib on headless CI)
    _HAVE_QT = False

import luna_gate
import loky_computer_agent
import loky_control_sessions
from modules.integration.permissions_bridge import (
    central_permissions_for_gate,
    make_central_sync_callback, sync_legacy_gate,
)

# Snapshot of the real webbrowser.open at import time; used by
# TestComputerAgentCentralGating to prove test isolation (no leaked fake).
_REAL_WEBBROWSER_OPEN = loky_computer_agent.webbrowser.open

# NOTE: the per-module autouse luna_gate reset fixture was centralized in
# tests/conftest.py (_luna_gate_isolated) — it resets the global gate after
# every test in the whole suite.


# ---------------------------------------------------------------------------
# Legacy foundation keeps its real APIs (behavioral, real object in tmp_path)
# ---------------------------------------------------------------------------

class TestLegacyFoundationPreserved:
    def _foundation(self, tmp_path):
        from loky_foundation import LOKYFoundation
        return LOKYFoundation(tmp_path)

    def test_separate_identity_from_app_foundation(self, tmp_path):
        from modules.integration import AppFoundation
        legacy = self._foundation(tmp_path)
        integration = AppFoundation()
        assert legacy is not integration
        assert isinstance(legacy, object)

    def test_system_guidance_callable(self, tmp_path):
        legacy = self._foundation(tmp_path)
        text = legacy.system_guidance('normal')
        assert isinstance(text, str) and text.strip()

    def test_catalog_and_status_reports(self, tmp_path):
        legacy = self._foundation(tmp_path)
        assert isinstance(legacy.catalog_report(), str)
        assert isinstance(legacy.status_report(), str)

    def test_memory_add_and_search(self, tmp_path):
        legacy = self._foundation(tmp_path)
        legacy.memory.add('مشروع لونا يستخدم Python', kind='fact')
        hits = legacy.memory.search('لونا')
        assert isinstance(hits, list) and hits

    def test_hybrid_retriever_attribute_assignable(self, tmp_path):
        legacy = self._foundation(tmp_path)
        sentinel = object()
        legacy.memory.hybrid = sentinel
        assert legacy.memory.hybrid is sentinel

    def test_legacy_foundation_valid_when_integration_init_fails(self, tmp_path, monkeypatch):
        """APP_FOUNDATION.initialize() failure must not invalidate the legacy object."""
        import modules.integration.bootstrap as bootstrap
        from modules.integration import AppFoundation

        class _BrokenRouter:
            provider = 'broken'

        legacy = self._foundation(tmp_path)
        integration = AppFoundation()

        def _boom(_manifest):
            raise RuntimeError('simulated integration init failure')

        monkeypatch.setattr(bootstrap, 'require_valid_manifest', _boom)
        with pytest.raises(RuntimeError):
            integration.initialize(model_router=_BrokenRouter(),
                                   context_memory_fn=lambda conv, q='', **kw: conv)
        # Legacy foundation still fully functional afterwards.
        assert isinstance(legacy.system_guidance(), str)
        assert isinstance(legacy.catalog_report(), str)
        assert isinstance(legacy.status_report(), str)


# ---------------------------------------------------------------------------
# Permission bridge: legacy UI gates -> central PermissionManager
# ---------------------------------------------------------------------------

class TestPermissionsBridge:
    def test_mapping_covers_legacy_gate_ids(self):
        for gate_id in ('computer_agent', 'screen_view', 'launch_apps', 'web_access',
                        'workflow_automation', 'file_create', 'file_edit',
                        'window_automation', 'mouse_keyboard', 'camera_capture'):
            assert central_permissions_for_gate(gate_id), gate_id
        assert central_permissions_for_gate('unknown_gate') == ()

    def test_sync_grant_records_central_session_approval(self):
        permissions = PermissionManager()
        results = sync_legacy_gate(permissions, 'launch_apps', True, 'user allowed')
        assert results and results[0][0] == 'granted' and results[0][1] == 'app_control'
        gate = ExecutionGate(permissions)
        gate.require('app_control', 'launch', origin='agent')  # central approval reached

    def test_sync_revoke_denies_central_execution(self):
        permissions = PermissionManager()
        sync_legacy_gate(permissions, 'launch_apps', True)
        sync_legacy_gate(permissions, 'launch_apps', False)
        # The central record itself must be revoked, not just the UI flag.
        assert not permissions.approvals.has_valid_approval('app_control')
        gate = ExecutionGate(permissions)
        with pytest.raises(PermissionDenied):
            gate.require('app_control', 'launch', origin='agent')

    def test_callback_audits_skip_without_permissions(self):
        audits = []
        callback = make_central_sync_callback(lambda: None, lambda e, d: audits.append((e, d)))
        callback('launch_apps', True)
        assert audits and audits[0][0] == 'permission_sync_skipped'

    def test_callback_syncs_and_audits_with_permissions(self):
        audits = []
        permissions = PermissionManager()
        callback = make_central_sync_callback(lambda: permissions,
                                              lambda e, d: audits.append((e, d)))
        callback('screen_view', True)
        assert audits and audits[0][0] == 'permission_central_sync'
        gate = ExecutionGate(permissions)
        gate.require('privacy_read', 'screen read', origin='agent')


# ---------------------------------------------------------------------------
# PcRemote fail-closed matrix (fake APIs only)
# ---------------------------------------------------------------------------

class _FakeApi:
    def __init__(self):
        self.calls = []

    def sys_status(self):
        return {'cpu': 1, 'ram_percent': 1, 'ram_used': 1, 'ram_total': 2,
                'disk_free': 1, 'disk_total': 2}

    def processes(self, n):
        return []

    def kill(self, name):
        self.calls.append(('kill', name))
        return 1

    def list_dir(self, path):
        self.calls.append(('list_dir', path))
        return [{'name': 'a.txt', 'dir': False}]

    def read_file(self, path):
        self.calls.append(('read_file', path))
        return b'data'

    def write_file(self, path, raw):
        self.calls.append(('write_file', path))

    def mouse_move(self, dx, dy):
        self.calls.append(('mouse_move', dx, dy))

    def mouse_abs(self, x, y):
        self.calls.append(('mouse_abs', x, y))

    def mouse_click(self, kind):
        self.calls.append(('mouse_click', kind))

    def scroll(self, amount):
        self.calls.append(('scroll', amount))

    def type_text(self, text):
        self.calls.append(('type_text', text))

    def hotkey(self, keys):
        self.calls.append(('hotkey', tuple(keys)))

    def clip_get(self):
        self.calls.append(('clip_get',))
        return 'secret clipboard'

    def clip_set(self, text):
        self.calls.append(('clip_set', text))

    def screenshot(self):
        self.calls.append(('screenshot',))
        return b'img'

    def power(self, kind):
        self.calls.append(('power', kind))

    def launch_app(self, name):
        self.calls.append(('app', name))
        return True, 'opened'

    def open_url(self, url):
        self.calls.append(('url', url))


class TestPcRemoteFailClosedMatrix:
    def _remote(self, tmp_path):
        from loky_pc_remote import PcRemote
        return PcRemote(api=_FakeApi(), roots=[tmp_path], inbox=tmp_path,
                        macros_path=tmp_path / 'macros.json')

    def _gate(self, permissions=None):
        gate = ExecutionGate(permissions or PermissionManager())
        luna_gate.configure(gate)
        return gate

    def test_list_dir_denied_without_gate_api_never_called(self, tmp_path):
        remote = self._remote(tmp_path)
        result = remote.run('list_dir', arg=str(tmp_path))
        assert result['ok'] is False
        assert 'DENIED by central permissions' in result['message']
        assert remote.api.calls == []

    def test_list_dir_allowed_with_central_privacy_read_approval(self, tmp_path):
        remote = self._remote(tmp_path)
        gate = self._gate()
        gate.permissions.approvals.grant('privacy_read', 'browse files remotely', scope='session')
        result = remote.run('list_dir', arg=str(tmp_path))
        assert result['ok'] is True
        assert remote.api.calls and remote.api.calls[0][0] == 'list_dir'

    def test_type_text_denied_without_gate(self, tmp_path):
        remote = self._remote(tmp_path)
        result = remote.run('type_text', arg='hello', data={'text': 'hello'})
        assert result['ok'] is False and 'DENIED' in result['message']
        assert remote.api.calls == []

    def test_type_text_allowed_with_app_control_approval(self, tmp_path):
        remote = self._remote(tmp_path)
        gate = self._gate()
        gate.permissions.approvals.grant('app_control', 'typing', scope='session')
        result = remote.run('type_text', arg='hello', data={'text': 'hello'})
        assert result['ok'] is True
        assert ('type_text', 'hello') in remote.api.calls

    def test_screenshot_requires_privacy_read(self, tmp_path):
        remote = self._remote(tmp_path)
        gate = self._gate()
        gate.permissions.approvals.grant('app_control', 'misc', scope='session')
        result = remote.run('screenshot')
        assert result['ok'] is False and 'DENIED' in result['message']
        # privacy_read approval unlocks it
        gate.permissions.approvals.grant('privacy_read', 'screen', scope='session')
        result = remote.run('screenshot')
        assert result['ok'] is True
        assert ('screenshot',) in remote.api.calls

    def test_clip_get_requires_privacy_read(self, tmp_path):
        remote = self._remote(tmp_path)
        self._gate()
        result = remote.run('clip_get')
        assert result['ok'] is False and 'DENIED' in result['message']
        assert remote.api.calls == []

    def test_macro_run_denied_without_gate(self, tmp_path):
        remote = self._remote(tmp_path)
        macros = {'demo': [{'action': 'key_combo', 'arg': 'ctrl+c'}]}
        remote.macros_path.write_text(json.dumps(macros), encoding='utf-8')
        result = remote.run('macro_run', arg='demo')
        assert result['ok'] is False and 'DENIED' in result['message']
        assert remote.api.calls == []

    def test_macro_save_denied_without_gate(self, tmp_path):
        remote = self._remote(tmp_path)
        result = remote.run('macro_save', arg='', data={'name': 'm1', 'steps': [{'action': 'key_combo', 'arg': 'ctrl+c'}]})
        assert result['ok'] is False and 'DENIED' in result['message']

    def test_expired_approval_denied(self, tmp_path):
        remote = self._remote(tmp_path)
        gate = self._gate()
        gate.permissions.approvals.grant('privacy_read', 'expired', scope='session')
        # Force expiry directly: an expired approval must never authorize.
        for approval in gate.permissions.approvals._approvals.values():
            approval.expires_at = '2000-01-01T00:00:00'
        assert not gate.permissions.approvals.has_valid_approval('privacy_read')
        result = remote.run('list_dir', arg=str(tmp_path))
        assert result['ok'] is False and 'DENIED' in result['message']
        assert remote.api.calls == []

    def test_revoked_approval_denied(self, tmp_path):
        remote = self._remote(tmp_path)
        gate = self._gate()
        approval = gate.permissions.approvals.grant('privacy_read', 'revoke me', scope='session')
        gate.permissions.approvals.revoke(approval.id, 'owner revoked')
        result = remote.run('list_dir', arg=str(tmp_path))
        assert result['ok'] is False and 'DENIED' in result['message']

    def test_once_approval_executes_exactly_once(self, tmp_path):
        remote = self._remote(tmp_path)
        gate = self._gate()
        gate.permissions.approvals.grant('app_control', 'one shot', scope='once')
        assert remote.run('type_text', arg='x', data={'text': 'x'})['ok'] is True
        assert remote.run('type_text', arg='x', data={'text': 'x'})['ok'] is False
        assert len([c for c in remote.api.calls if c[0] == 'type_text']) == 1

    def test_emergency_stop_denies_everything(self, tmp_path):
        remote = self._remote(tmp_path)
        gate = self._gate()
        gate.permissions.approvals.grant('privacy_read', 'browse', scope='session')
        gate.set_emergency_stop(True)
        result = remote.run('list_dir', arg=str(tmp_path))
        assert result['ok'] is False and 'DENIED' in result['message']
        gate.set_emergency_stop(False)
        assert remote.run('list_dir', arg=str(tmp_path))['ok'] is True

    def test_local_token_cannot_bypass_central_gate(self, tmp_path):
        remote = self._remote(tmp_path)
        self._gate()  # configured, but NO approvals
        # kill_process is a confirm action: a valid local token is issued first,
        # but without central approval the execution must still be denied.
        first = remote.run('kill_process', arg='notepad')
        assert first.get('needs_confirm') is True and first.get('token')
        result = remote.run('kill_process', arg='notepad', confirm_token=first['token'])
        assert result['ok'] is False and 'DENIED' in result['message']
        assert remote.api.calls == []

    def test_low_risk_status_works_without_gate(self, tmp_path):
        # status/processes stay intentionally gateless (read-only telemetry).
        remote = self._remote(tmp_path)
        result = remote.run('status')
        assert result['ok'] is True

    def test_remote_pc_state_changes_require_central_app_control(self, tmp_path):
        remote = self._remote(tmp_path)
        for action in ('lock', 'volume_up', 'mute', 'play_pause', 'next', 'prev'):
            result = remote.run(action)
            assert result['ok'] is False, action
            assert 'DENIED by central permissions' in result['message'], action
        assert remote.api.calls == []

    def test_remote_pc_state_changes_work_with_central_app_control(self, tmp_path):
        remote = self._remote(tmp_path)
        gate = self._gate()
        gate.permissions.approvals.grant('app_control', 'owner approved remote controls', scope='session')
        for action in ('lock', 'volume_up', 'mute', 'play_pause', 'next', 'prev'):
            result = remote.run(action)
            assert result['ok'] is True, action
        assert ('lock',) in remote.api.calls
        assert ('key', 'volume_up', 5) in remote.api.calls
        assert ('key', 'mute', 1) in remote.api.calls
        assert ('key', 'play_pause', 1) in remote.api.calls

    def test_cancel_power_remains_available_without_central_approval(self, tmp_path):
        remote = self._remote(tmp_path)
        result = remote.run('cancel_power')
        assert result['ok'] is True
        assert ('cancel',) in remote.api.calls


# ---------------------------------------------------------------------------
# Qt event bridge lifecycle
# ---------------------------------------------------------------------------

class TestQtBridgeLifecycle:
    @pytest.mark.skipif(not _HAVE_QT, reason='PySide6 not importable in this environment')
    def test_bridge_shutdown_unsubscribes(self):
        from modules.foundation.events import EventBus
        from modules.integration import QtEventBridge
        bus = EventBus()
        bridge = QtEventBridge(bus)
        published = {'n': 0}

        def _on_event(_event):
            published['n'] += 1

        bridge.event_received.connect(_on_event)
        bus.publish('message.completed', {'conversation_id': 'c1', 'message_id': 'm1'}, source='test')
        bridge.shutdown()
        before = published['n']
        bus.publish('message.completed', {'conversation_id': 'c1', 'message_id': 'm2'}, source='test')
        assert published['n'] == before  # no delivery after shutdown

    @pytest.mark.skipif(not _HAVE_QT, reason='PySide6 not importable in this environment')
    def test_bridge_double_shutdown_safe(self):
        from modules.foundation.events import EventBus
        from modules.integration import QtEventBridge
        bridge = QtEventBridge(EventBus())
        bridge.shutdown()
        bridge.shutdown()  # idempotent cleanup


class TestComputerAgentCentralGating:
    """Agent-originated open_app/open_url are centrally authorized at the
    execution point (same rule as PcRemote and the agent shell path)."""

    def _agent(self, monkeypatch):
        """Return (agent, launches, urls). webbrowser.open is replaced via
        the monkeypatch fixture so pytest guarantees restoration after each
        test, regardless of how far the test ran or whether it failed."""
        from loky_computer_agent import ComputerAgent

        class _FakeDriver:
            def size(self):
                return (1000, 1000)

        launches, urls = [], []

        def _launch(name):
            launches.append(name)
            return True, 'launched'

        monkeypatch.setattr(
            loky_computer_agent.webbrowser, 'open',
            lambda url: urls.append(url) or True,
        )
        agent = ComputerAgent(_FakeDriver(), vision=lambda *a: '{}',
                              confirm=lambda d: False, launch_app=_launch)
        return agent, launches, urls

    def test_open_app_denied_without_central_gate(self, monkeypatch):
        luna_gate.configure(None)
        agent, launches, _ = self._agent(monkeypatch)
        out = agent._execute({'action': 'open_app', 'name': 'notepad'})
        assert 'DENIED by central permissions' in out
        assert launches == []

    def test_open_app_allowed_with_valid_session_approval(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant('app_control', 'agent app launch', scope='session')
        agent, launches, _ = self._agent(monkeypatch)
        out = agent._execute({'action': 'open_app', 'name': 'notepad'})
        assert out.startswith('opened:') and launches == ['notepad']

    def test_open_url_denied_without_central_gate(self, monkeypatch):
        luna_gate.configure(None)
        agent, _, urls = self._agent(monkeypatch)
        out = agent._execute({'action': 'open_url', 'url': 'https://example.com'})
        assert 'DENIED by central permissions' in out
        assert urls == []

    def test_open_url_allowed_with_valid_session_approval(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant('browser', 'agent browser nav', scope='session')
        agent, _, urls = self._agent(monkeypatch)
        out = agent._execute({'action': 'open_url', 'url': 'https://example.com'})
        assert out == 'opened url' and urls == ['https://example.com']

    def test_open_app_denied_when_approval_revoked(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant('app_control', 'agent app launch', scope='session')
        agent, launches, _ = self._agent(monkeypatch)
        gate.permissions.revoke_permission('app_control', 'revoked')
        out = agent._execute({'action': 'open_app', 'name': 'notepad'})
        assert 'DENIED' in out and launches == []

    def test_open_app_denied_when_emergency_stop_active(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant('app_control', 'agent app launch', scope='session')
        gate.set_emergency_stop(True)
        agent, launches, _ = self._agent(monkeypatch)
        out = agent._execute({'action': 'open_app', 'name': 'notepad'})
        assert 'DENIED' in out and launches == []

    def test_open_url_denied_when_approval_revoked(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant('browser', 'x', scope='session')
        agent, _, urls = self._agent(monkeypatch)
        gate.permissions.revoke_permission('browser', 'revoked')
        out = agent._execute({'action': 'open_url', 'url': 'https://example.com'})
        assert 'DENIED' in out and urls == []

    def test_open_url_denied_when_emergency_stop_active(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant('browser', 'x', scope='session')
        gate.set_emergency_stop(True)
        agent, _, urls = self._agent(monkeypatch)
        out = agent._execute({'action': 'open_url', 'url': 'https://example.com'})
        assert 'DENIED' in out and urls == []

    def test_open_app_denied_when_approval_expired(self, monkeypatch):
        """Agent-specific expiry case (previously covered only in shared
        permission-manager tests): an expired central approval never
        authorizes an agent-originated launch."""
        from datetime import datetime, timedelta, timezone
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        approval = gate.permissions.approvals.grant(
            "app_control", "agent app launch", scope="session", ttl_minutes=5)
        approval.expires_at = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
        agent, launches, _ = self._agent(monkeypatch)
        out = agent._execute({"action": "open_app", "name": "notepad"})
        assert "DENIED by central permissions" in out and launches == []

    def test_open_url_denied_when_approval_expired(self, monkeypatch):
        from datetime import datetime, timedelta, timezone
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        approval = gate.permissions.approvals.grant(
            "browser", "agent browser nav", scope="session", ttl_minutes=5)
        approval.expires_at = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
        agent, _, urls = self._agent(monkeypatch)
        out = agent._execute({"action": "open_url", "url": "https://example.com"})
        assert "DENIED by central permissions" in out and urls == []

    def test_webbrowser_open_restored_between_tests(self, monkeypatch):
        """Explicit restoration proof. _REAL is snapshotted at module import;
        asserting identity here at test start proves no earlier test in this
        class leaked the fake webbrowser.open into the global module."""
        from loky_computer_agent import webbrowser as agent_webbrowser
        assert agent_webbrowser.open is _REAL_WEBBROWSER_OPEN
        agent, launches, urls = self._agent(monkeypatch)
        assert agent_webbrowser.open is not _REAL_WEBBROWSER_OPEN


class TestSessionReplayerCentralGating:
    """Replayed open_app/open_url are centrally authorized at the actual
    execution point (SessionReplayer._execute), with a truthful agent origin:
    a replay re-executes agent-decided actions, so the same rule the
    ComputerAgent applies to the identical side effect applies here.

    Isolation: webbrowser.open is replaced via monkeypatch (pytest restores it
    after every test) and the module-level autouse _reset_luna_gate fixture
    clears the central gate after each test."""

    _REAL_WEBBROWSER_OPEN = loky_control_sessions.webbrowser.open

    def _replayer(self, monkeypatch, actions, should_stop=None):
        """Return (replayer, launches, urls) for the given plan actions."""
        from loky_control_sessions import SessionReplayer

        class _FakeDriver:
            def size(self):
                return (1000, 1000)

            def click(self, x, y, button="left", clicks=1):
                pass

            def move(self, x, y):
                pass

            def scroll(self, x, y, dy):
                pass

        launches, urls = [], []

        def _launch(name):
            launches.append(name)
            return True, "launched"

        monkeypatch.setattr(
            loky_control_sessions.webbrowser, "open",
            lambda url: urls.append(url) or True,
        )
        replayer = SessionReplayer(
            _FakeDriver(), actions, launch_app=_launch,
            progress=lambda s: None,
            should_stop=should_stop or (lambda: False),
            step_delay=0,
        )
        return replayer, launches, urls

    # --- missing central gate (fail-closed) ---------------------------------

    def test_open_app_denied_without_central_gate(self, monkeypatch):
        luna_gate.configure(None)
        replayer, launches, _ = self._replayer(
            monkeypatch, [{"action": "open_app", "name": "notepad"}])
        out = replayer.run()
        assert "⛔" in out and "DENIED" not in out.splitlines()[0] and launches == []

    def test_open_url_denied_without_central_gate(self, monkeypatch):
        luna_gate.configure(None)
        replayer, _, urls = self._replayer(
            monkeypatch, [{"action": "open_url", "url": "https://example.com"}])
        out = replayer.run()
        assert "⛔" in out and urls == []

    def test_open_app_execute_reports_denial_and_never_calls_launcher(self, monkeypatch):
        luna_gate.configure(None)
        replayer, launches, _ = self._replayer(
            monkeypatch, [{"action": "open_app", "name": "notepad"}])
        out = replayer._execute({"action": "open_app", "name": "notepad"})
        assert out.startswith("DENIED by central permissions")
        assert launches == []

    def test_open_url_execute_reports_denial_and_never_calls_browser(self, monkeypatch):
        luna_gate.configure(None)
        replayer, _, urls = self._replayer(
            monkeypatch, [{"action": "open_url", "url": "https://example.com"}])
        out = replayer._execute({"action": "open_url", "url": "https://example.com"})
        assert out.startswith("DENIED by central permissions")
        assert urls == []

    # --- permitted path ------------------------------------------------------

    def test_open_app_allowed_with_valid_session_approval(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("app_control", "replay app launch", scope="session")
        replayer, launches, _ = self._replayer(
            monkeypatch, [{"action": "open_app", "name": "notepad"}])
        out = replayer.run()
        assert "COMPLETED_UNVERIFIED" in out and launches == ["notepad"]

    def test_open_url_allowed_with_valid_session_approval(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("browser", "replay browser nav", scope="session")
        replayer, _, urls = self._replayer(
            monkeypatch, [{"action": "open_url", "url": "https://example.com"}])
        out = replayer.run()
        assert "COMPLETED_UNVERIFIED" in out and urls == ["https://example.com"]

    # --- revoked approval -----------------------------------------------------

    def test_open_app_denied_when_approval_revoked(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("app_control", "replay app launch", scope="session")
        replayer, launches, _ = self._replayer(
            monkeypatch, [{"action": "open_app", "name": "notepad"}])
        gate.permissions.revoke_permission("app_control", "revoked")
        out = replayer.run()
        assert "⛔" in out and "DENIED" not in out.splitlines()[0] and launches == []

    def test_open_url_denied_when_approval_revoked(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("browser", "replay browser nav", scope="session")
        replayer, _, urls = self._replayer(
            monkeypatch, [{"action": "open_url", "url": "https://example.com"}])
        gate.permissions.revoke_permission("browser", "revoked")
        out = replayer.run()
        assert "⛔" in out and urls == []

    # --- expired approval -----------------------------------------------------

    def test_open_app_denied_when_approval_expired(self, monkeypatch):
        from datetime import datetime, timedelta, timezone
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        approval = gate.permissions.approvals.grant(
            "app_control", "replay app launch", scope="session", ttl_minutes=5)
        approval.expires_at = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
        replayer, launches, _ = self._replayer(
            monkeypatch, [{"action": "open_app", "name": "notepad"}])
        out = replayer.run()
        assert "⛔" in out and "DENIED" not in out.splitlines()[0] and launches == []

    def test_open_url_denied_when_approval_expired(self, monkeypatch):
        from datetime import datetime, timedelta, timezone
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        approval = gate.permissions.approvals.grant(
            "browser", "replay browser nav", scope="session", ttl_minutes=5)
        approval.expires_at = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
        replayer, _, urls = self._replayer(
            monkeypatch, [{"action": "open_url", "url": "https://example.com"}])
        out = replayer.run()
        assert "⛔" in out and urls == []

    # --- emergency stop -------------------------------------------------------

    def test_open_app_denied_when_emergency_stop_active(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("app_control", "replay app launch", scope="session")
        gate.set_emergency_stop(True)
        replayer, launches, _ = self._replayer(
            monkeypatch, [{"action": "open_app", "name": "notepad"}])
        out = replayer.run()
        assert "⛔" in out and "DENIED" not in out.splitlines()[0] and launches == []

    def test_open_url_denied_when_emergency_stop_active(self, monkeypatch):
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("browser", "replay browser nav", scope="session")
        gate.set_emergency_stop(True)
        replayer, _, urls = self._replayer(
            monkeypatch, [{"action": "open_url", "url": "https://example.com"}])
        out = replayer.run()
        assert "⛔" in out and urls == []

    # --- preserved safeguards --------------------------------------------------

    def test_non_http_url_still_refused_before_any_gate_or_browser_call(self, monkeypatch):
        """URL scheme validation stays intact and runs BEFORE the central gate."""
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("browser", "replay browser nav", scope="session")
        replayer, _, urls = self._replayer(
            monkeypatch, [{"action": "open_url", "url": "file:///etc/passwd"}])
        out = replayer._execute({"action": "open_url", "url": "file:///etc/passwd"})
        assert out.startswith("refused") and urls == []

    def test_safe_non_gated_steps_still_execute_during_run(self, monkeypatch):
        """The pre-existing safeguards (safe-action filtering, click/wait steps,
        per-step stop checks) remain intact alongside the new central gate."""
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("app_control", "replay app launch", scope="session")
        gate.permissions.approvals.grant("browser", "replay browser nav", scope="session")
        click_log = []

        class _RecordingDriver:
            def size(self):
                return (1000, 1000)

            def click(self, x, y, button="left", clicks=1):
                click_log.append((x, y))

            def move(self, x, y):
                pass

            def scroll(self, x, y, dy):
                pass

        from loky_control_sessions import SessionReplayer
        monkeypatch.setattr(
            loky_control_sessions.webbrowser, "open",
            lambda url: urls.append(url) or True,
        )
        urls: list = []
        replayer = SessionReplayer(
            _RecordingDriver(),
            [
                {"action": "click", "x": 100, "y": 200},
                {"action": "open_app", "name": "notepad"},
                {"action": "open_url", "url": "https://example.com"},
                {"action": "type", "text": "sensitive typing never replays"},
            ],
            launch_app=lambda name: (True, "launched"),
            step_delay=0,
        )
        assert len(replayer.actions) == 3  # sensitive 'type' filtered out
        out = replayer.run()
        assert "COMPLETED_UNVERIFIED" in out
        assert len(click_log) == 1 and urls == ["https://example.com"]

    def test_run_stops_between_steps_when_should_stop_fires(self, monkeypatch):
        """The per-step emergency/stop check in run() still prevents later steps
        even when every permission is granted."""
        from modules.foundation.permissions import PermissionManager
        gate = ExecutionGate(PermissionManager())
        luna_gate.configure(gate)
        gate.permissions.approvals.grant("app_control", "replay app launch", scope="session")
        state = {"calls": 0}

        def _stop_after_first():
            state["calls"] += 1
            return state["calls"] > 1  # stop before step 2

        replayer, launches, _ = self._replayer(
            monkeypatch,
            [{"action": "open_app", "name": "calc"},
             {"action": "open_app", "name": "notepad"}],
            should_stop=_stop_after_first,
        )
        out = replayer.run()
        assert "\u23f9" in out and launches == ["calc"]

    def test_webbrowser_open_restored_between_tests(self, monkeypatch):
        """Restoration proof for this class: the fake browser opener set on the
        replay module must never leak into the real module attribute."""
        real_open = type(self)._REAL_WEBBROWSER_OPEN
        assert loky_control_sessions.webbrowser.open is real_open
        replayer, _, urls = self._replayer(
            monkeypatch, [{"action": "open_url", "url": "https://example.com"}])
        assert loky_control_sessions.webbrowser.open is not real_open
        assert urls == []  # denied (no gate configured) — nothing executed


class TestPcRemoteSafePathValidation:
    """Direct regression tests for PcRemote._safe_path (path-validation boundary).

    What these tests prove:
    - Paths outside the configured allowed roots are rejected (traversal escape).
    - Blocked directory parts, file names, and extensions are rejected.
    - Existence requirements behave correctly for both must_exist values.

    TOCTOU honesty: _safe_path resolves symlinks *at validation time*, so a
    symlink that already points outside the allowed roots is rejected. The
    residual race — a symlink swapped between validation and the actual file
    read/write in get_file/put_file — is NOT covered by these tests and cannot
    be proven from mocked tests on Linux; it is recorded in
    SECURITY_EXECUTION_PATH_AUDIT.md as requiring real-Windows verification.
    """

    @staticmethod
    def _pc(tmp_path):
        import loky_pc_remote
        root = tmp_path / "allowed"
        root.mkdir()
        return loky_pc_remote.PcRemote(roots=[str(root)]), root

    def test_relative_path_stays_inside_allowed_root(self, tmp_path):
        pc, root = self._pc(tmp_path)
        assert pc._safe_path("sub/dir/file.txt", must_exist=False) == (root / "sub" / "dir" / "file.txt").resolve()

    def test_traversal_outside_allowed_root_rejected(self, tmp_path):
        pc, _root = self._pc(tmp_path)
        with pytest.raises(ValueError):
            pc._safe_path("../outside.txt", must_exist=False)
        with pytest.raises(ValueError):
            pc._safe_path("sub/../../outside.txt", must_exist=False)

    def test_absolute_path_outside_roots_rejected(self, tmp_path):
        pc, _root = self._pc(tmp_path)
        with pytest.raises(ValueError):
            pc._safe_path(str(tmp_path / "elsewhere" / "f.txt"), must_exist=False)

    def test_blocked_directory_part_rejected(self, tmp_path):
        pc, _root = self._pc(tmp_path)
        for part in (".ssh", "lok_data", "credentials"):
            with pytest.raises(ValueError):
                pc._safe_path(f"{part}/x", must_exist=False)

    def test_blocked_name_and_extension_rejected(self, tmp_path):
        pc, _root = self._pc(tmp_path)
        with pytest.raises(ValueError):
            pc._safe_path(".env", must_exist=False)
        with pytest.raises(ValueError):
            pc._safe_path("server.pem", must_exist=False)
        with pytest.raises(ValueError):
            pc._safe_path("vault.kdbx", must_exist=False)

    def test_must_exist_missing_rejected_optional_allowed(self, tmp_path):
        pc, root = self._pc(tmp_path)
        missing = root / "not_here.txt"
        with pytest.raises(ValueError):
            pc._safe_path(str(missing))  # must_exist=True default
        assert pc._safe_path(str(missing), must_exist=False) == missing.resolve()

    def test_existing_symlink_escaping_root_rejected(self, tmp_path):
        pc, root = self._pc(tmp_path)
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("x", encoding="utf-8")
        link = root / "jump.txt"
        try:
            link.symlink_to(outside / "secret.txt")
        except (OSError, NotImplementedError):
            pytest.skip("symlink creation not permitted in this environment")
        with pytest.raises(ValueError):
            pc._safe_path("jump.txt")  # resolved target is outside the allowed roots
