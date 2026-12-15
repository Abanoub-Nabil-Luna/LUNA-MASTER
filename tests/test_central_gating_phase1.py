# -*- coding: utf-8 -*-
"""اختبارات إغلاق الأمان للمرحلة الأولى — D-01/D-02/D-03/D-04.

تثبت (من الكود الحقيقي، لا أكواد مصغّرة للبوابة نفسها):
- كل فعل محاكاة مدخلات مولَّد من الوكيل يمر بالبوابة المركزية عند نقطة التنفيذ (D-01).
- الرفض يترك صفر آثار جانبية (لا لمس للسائق/الملف/الشبكة).
- لا يمكن تجاوز الموافقة بتغيير وسم الأصل — البوابة المركزية تطلب موافقة حية
  لكل المستويات في APPROVAL_REQUIRED أينما وُجدت بوابة (بغضّ النظر عن الأصل).
- الموافقات المؤقتة تنتهي وتُستهلك (once) كما ينبغي.
- إيقاف الطوارئ يمنع كل شيء فورًا.
- مسارات أصل-المستخدم (تطبيق/مجلد/موقع/كتابة ملف) محكومة عند نقطة التنفيذ (D-03)،
  وfs_write موصول بالبوابة فعليًا.
- الهجرة المرحلية لـshell (D-02): الوسائط المنظمة تُنفَّذ shell=False مع اختبار
  تكافؤ ضد المسار النصي القائم.
- المرور الانتقالي لأصل-المستخدم بلا بوابة (D-04) يُسجَّل تحذيرًا مرة واحدة.
- فشل/خلل تهيئة البوابة = رفض (fail-closed) لا تنفيذ حساس.
"""
from __future__ import annotations

import logging
import time
import os

import pytest

import luna_gate
import computer_control
from loky_computer_agent import ComputerAgent
from lok_partial_features import PartialFeatureSuite
from modules.foundation.permissions import PermissionDenied, PermissionManager
from modules.integration import ExecutionGate


class _RecordingDriver:
    """سائق وهمي يسجل كل لمسة — لإثبات صفر آثار جانبية عند الرفض."""

    def __init__(self):
        self.calls: list[str] = []

    def size(self):
        return (1000, 1000)

    def click(self, x, y, button="left", clicks=1):
        self.calls.append(f"click {x},{y}")

    def move(self, x, y):
        self.calls.append(f"move {x},{y}")

    def drag(self, x, y, tx, ty):
        self.calls.append(f"drag {x},{y}->{tx},{ty}")

    def scroll(self, x, y, notches):
        self.calls.append(f"scroll {x},{y}")

    def hotkey(self, keys):
        self.calls.append(f"key {'+'.join(keys)}")

    def type_text(self, text):
        self.calls.append(f"type {text[:20]}")


def _agent_with_driver(monkeypatch):
    driver = _RecordingDriver()
    agent = ComputerAgent(driver, vision=lambda *a: "{}", confirm=lambda d: False)
    return agent, driver


def _configured_gate(*, approval: str | None = None):
    gate = ExecutionGate(PermissionManager())
    luna_gate.configure(gate)
    if approval:
        gate.permissions.approvals.grant(approval, 'test session grant', scope='session')
    return gate


# ---------------------------------------------------------------------------
# D-01 — أفعال الإدخال خلف البوابة المركزية
# ---------------------------------------------------------------------------

class TestD01InputActionsCentralGating:
    INPUT_ACTIONS = [
        {'action': 'click', 'x': 500, 'y': 500},
        {'action': 'double_click', 'x': 500, 'y': 500},
        {'action': 'right_click', 'x': 500, 'y': 500},
        {'action': 'move', 'x': 500, 'y': 500},
        {'action': 'type', 'text': 'hello'},
        {'action': 'key', 'keys': 'enter'},
        {'action': 'scroll', 'x': 500, 'y': 500, 'dy': 3},
        {'action': 'drag', 'x': 100, 'y': 100, 'to_x': 200, 'to_y': 200},
    ]

    def test_input_denied_without_central_gate(self, monkeypatch):
        """بلا بوابة: أصل-الوكيل مرفوض (fail-closed) — لا فعل إدخال يمر."""
        luna_gate.configure(None)
        for act in self.INPUT_ACTIONS:
            agent, driver = _agent_with_driver(monkeypatch)
            out = agent._execute(dict(act))
            assert 'DENIED by central permissions' in out, act
            assert driver.calls == [], f"side effect despite denial: {act}"

    def test_input_allowed_with_session_approval(self, monkeypatch):
        _configured_gate(approval='computer_input')
        for act in self.INPUT_ACTIONS:
            agent, driver = _agent_with_driver(monkeypatch)
            out = agent._execute(dict(act))
            assert not out.startswith('DENIED'), act
            assert driver.calls, f"allowed action must execute: {act}"

    def test_input_denied_when_approval_revoked(self, monkeypatch):
        gate = _configured_gate(approval='computer_input')
        gate.permissions.revoke_permission('computer_input', 'revoked mid-session')
        agent, driver = _agent_with_driver(monkeypatch)
        out = agent._execute({'action': 'click', 'x': 500, 'y': 500})
        assert 'DENIED by central permissions' in out and driver.calls == []

    def test_input_denied_on_emergency_stop(self, monkeypatch):
        gate = _configured_gate(approval='computer_input')
        gate.set_emergency_stop(True)
        agent, driver = _agent_with_driver(monkeypatch)
        out = agent._execute({'action': 'type', 'text': 'hello'})
        assert 'DENIED by central permissions' in out and driver.calls == []

    def test_input_denied_when_approval_expired(self, monkeypatch):
        import time as _time
        gate = _configured_gate()
        # grant() يرجع نسخة معزولة (تحصين ضد التلاعب) — الانتهاء الحقيقي عبر TTL.
        gate.permissions.approvals.grant(
            'computer_input', 'x', scope='session', ttl_seconds=0.05)
        _time.sleep(0.1)
        agent, driver = _agent_with_driver(monkeypatch)
        out = agent._execute({'action': 'key', 'keys': 'ctrl+s'})
        assert 'DENIED by central permissions' in out and driver.calls == []

    def test_once_approval_is_consumed_by_first_action(self, monkeypatch):
        """موافقة «مرة-واحدة» تُستهلك بفعل واحد — الفعل الثاني مرفوض."""
        gate = _configured_gate()
        gate.permissions.approvals.grant('computer_input', 'once', scope='once')
        agent, driver = _agent_with_driver(monkeypatch)
        first = agent._execute({'action': 'click', 'x': 500, 'y': 500})
        second = agent._execute({'action': 'click', 'x': 600, 'y': 600})
        assert not first.startswith('DENIED')
        assert 'DENIED by central permissions' in second
        assert len(driver.calls) == 1

    def test_denial_of_bad_input_does_not_burn_approval(self, monkeypatch):
        """رفض مُدخل غير صالح يحدث قبل البوابة — لا يستهلك موافقة."""
        gate = _configured_gate()
        gate.permissions.approvals.grant('computer_input', 'once', scope='once')
        agent, driver = _agent_with_driver(monkeypatch)
        assert agent._execute({'action': 'type', 'text': ''}).startswith('refused')
        assert agent._execute({'action': 'key', 'keys': ''}).startswith('refused')
        # الموافقة ما زالت حية لفعل صالح لاحق:
        assert not agent._execute({'action': 'click', 'x': 1, 'y': 1}).startswith('DENIED')


class TestOriginCannotBypass:
    def test_user_origin_label_never_bypasses_required_approval(self):
        """تغيير وسم الأصل لا يتجاوز البوابة: مع بوابة مُهيأة، المستويات في
        APPROVAL_REQUIRED تحتاج موافقة مركزية حية بغضّ النظر عن الأصل."""
        _configured_gate()  # بوابة مُهيأة بلا أي موافقات
        for permission in ('app_control', 'shell', 'browser', 'fs_write'):
            with pytest.raises(PermissionDenied):
                luna_gate.require(permission, 'x', origin='user')

    def test_emergency_stop_blocks_even_low_risk_checks(self):
        gate = _configured_gate(approval='app_control')
        gate.set_emergency_stop(True)
        assert gate.check('app_control', 'x', origin='user') is False


# ---------------------------------------------------------------------------
# D-03 — مسارات أصل-المستخدم عند نقطة التنفيذ + توصيل fs_write
# ---------------------------------------------------------------------------

class TestD03UserOriginGating:
    def test_launch_app_denied_with_gate_and_no_approval(self, monkeypatch):
        _configured_gate()  # بلا موافقات
        monkeypatch.setattr(computer_control, 'find_app', lambda name: 'C:/app.exe')
        started = []
        monkeypatch.setattr(computer_control.os, 'startfile',
                            lambda t: started.append(t), raising=False)
        ok, msg = computer_control.launch_app('notepad')
        assert ok is False and 'رُفض بواسطة نظام الصلاحيات المركزية' in msg
        assert started == []

    def test_launch_app_allowed_with_session_approval(self, monkeypatch):
        _configured_gate(approval='app_control')
        monkeypatch.setattr(computer_control, 'find_app', lambda name: 'C:/app.exe')
        monkeypatch.setattr(computer_control.os, 'name', 'nt', raising=False)
        started = []
        monkeypatch.setattr(computer_control.os, 'startfile',
                            lambda t: started.append(t), raising=False)
        ok, msg = computer_control.launch_app('notepad')
        assert ok is True and started == ['C:/app.exe']

    def test_open_website_denied_with_gate_and_no_approval(self, monkeypatch):
        _configured_gate()
        opened = []
        monkeypatch.setattr(computer_control.webbrowser, 'open',
                            lambda url, new=0: opened.append(url) or True)
        result = computer_control._open_website('يوتيوب')
        assert result is not None and 'رُفض بواسطة نظام الصلاحيات المركزية' in result[1]
        assert opened == []

    def test_open_folder_denied_with_gate_and_no_approval(self, monkeypatch, tmp_path):
        _configured_gate()
        (tmp_path / 'Downloads').mkdir()
        monkeypatch.setattr(computer_control.Path, 'home', lambda: tmp_path)
        started = []
        monkeypatch.setattr(computer_control.os, 'startfile',
                            lambda t: started.append(t), raising=False)
        ok, msg = computer_control.open_folder('downloads')
        assert ok is False and 'رُفض بواسطة نظام الصلاحيات المركزية' in msg
        assert started == []

    def test_no_gate_transitional_pass_is_kept(self, monkeypatch):
        """D-04 الانتقالي: بلا بوابة، أصل-المستخدم يمر عبر البوابات القائمة
        (سلوك قائم لم يتغير في هذه الدورة) — موثّق ومُسجَّل تحذيرًا."""
        luna_gate.configure(None)
        monkeypatch.setattr(computer_control, 'find_app', lambda name: 'C:/app.exe')
        monkeypatch.setattr(computer_control.os, 'name', 'nt', raising=False)
        started = []
        monkeypatch.setattr(computer_control.os, 'startfile',
                            lambda t: started.append(t), raising=False)
        ok, msg = computer_control.launch_app('notepad')
        assert ok is True and started == ['C:/app.exe']


class TestD03FsWriteWiring:
    def _suite(self, tmp_path):
        suite = PartialFeatureSuite(tmp_path / 'root')
        suite.state.setdefault('permission_gates', {})['file_create'] = True
        return suite

    def test_create_file_allowed_with_central_fs_write(self, tmp_path):
        _configured_gate(approval='fs_write')
        suite = self._suite(tmp_path)
        out = suite.create_file('hello.txt', 'محتوى')
        assert out.startswith('تم إنشاء الملف')
        assert (tmp_path / 'root' / 'generated' / 'hello.txt').read_text(encoding='utf-8') == 'محتوى'

    def test_create_file_denied_without_central_fs_write(self, tmp_path):
        """بوابة الواجهة مفعّلة لكن لا موافقة مركزية حية (أُبطلت) — الكتابة
        تُرفض عند نقطة التنفيذ ولا يُنشأ الملف."""
        gate = _configured_gate(approval='fs_write')
        suite = self._suite(tmp_path)
        gate.permissions.revoke_permission('fs_write', 'revoked')
        out = suite.create_file('blocked.txt', 'x')
        assert 'رُفض بواسطة نظام الصلاحيات المركزية' in out
        assert not (tmp_path / 'root' / 'generated' / 'blocked.txt').exists()

    def test_create_file_denied_on_emergency_stop(self, tmp_path):
        gate = _configured_gate(approval='fs_write')
        gate.set_emergency_stop(True)
        suite = self._suite(tmp_path)
        out = suite.create_file('blocked.txt', 'x')
        assert 'رُفض بواسطة نظام الصلاحيات المركزية' in out
        assert not (tmp_path / 'root' / 'generated' / 'blocked.txt').exists()

    def test_approve_file_edit_denied_without_central_fs_write(self, tmp_path):
        """مسار تعديل الملفات: حتى مع بوابة الواجهة مفعّلة، إبطال الموافقة
        المركزية يمنع الكتابة الفعلية (os.replace) عند نقطة التنفيذ."""
        gate = _configured_gate(approval='fs_write')
        suite = PartialFeatureSuite(tmp_path / 'root')
        suite.state.setdefault('permission_gates', {})['file_edit'] = True
        target = tmp_path / 'doc.txt'
        target.write_text('قبل المحتوى', encoding='utf-8')
        preview = suite.prepare_file_edit(str(target), 'قبل', 'بعد')
        pending_id = preview.split('المعرّف ')[1].split('.')[0]
        gate.permissions.revoke_permission('fs_write', 'revoked')
        out = suite.approve_file_edit(pending_id)
        assert 'رُفض بواسطة نظام الصلاحيات المركزية' in out
        assert target.read_text(encoding='utf-8') == 'قبل المحتوى'


# ---------------------------------------------------------------------------
# D-02 — الهجرة المرحلية لـshell: وسائط منظمة + تكافؤ
# ---------------------------------------------------------------------------

@pytest.mark.skipif(os.name != 'nt', reason='Windows cmd semantics')
class TestD02StructuredShellArgs:
    def test_args_list_runs_without_shell_interpretation(self, monkeypatch):
        """args تُنفَّذ shell=False — metacharacters تصل للبرنامج حرفيًا عبر
        argv بلا أي مشاركة لمُفسّر الأوامر (برنامج حقيقي غير cmd يستقبلها نصًّا)."""
        import sys
        _configured_gate(approval='shell')
        agent, _ = _agent_with_driver(monkeypatch)
        code = 'import sys; print("LIT:" + sys.argv[1])'
        out = agent._execute({'action': 'shell',
                              'args': [sys.executable, '-c', code, 'a&|>%TEMP%']})
        assert out.startswith('exit 0'), out
        assert 'LIT:a&|>%TEMP%' in out  # حرفيًا — لم يُفسَّر أي منها

    def test_string_path_would_interpret_but_args_path_does_not(self, monkeypatch):
        """التباين المفهومي: نفس الوسائط عبر المسار النصي shell=True تُفسَّر
        (& = أمر جديد)، عبر args تُمرَّر حرفيًا — هذا مضمون الهجرة."""
        import sys
        _configured_gate(approval='shell')
        agent, _ = _agent_with_driver(monkeypatch)
        code = 'import sys; print("LIT:" + sys.argv[1])'
        literal = agent._execute({'action': 'shell',
                                  'args': [sys.executable, '-c', code, 'x&echo INJECTED']})
        assert 'LIT:x&echo INJECTED' in literal  # وصلت argv حرفيًا، لا أمر ثانٍ
        injected = agent._execute({'action': 'shell',
                                   'command': f'"{sys.executable}" -c "print(1)" & echo INJECTED'})
        assert 'INJECTED' in injected  # المسار النصي يفسّر & — يبقى تحت البوابة كما هو

    def test_args_and_string_equivalence(self, monkeypatch):
        """تكافؤ المسارين لأمر بسيط: نفس رمز الخروج ونفس المخرجات."""
        _configured_gate(approval='shell')
        agent, _ = _agent_with_driver(monkeypatch)
        via_args = agent._execute({'action': 'shell', 'args': ['cmd', '/c', 'echo', 'LUNA-42']})
        via_string = agent._execute({'action': 'shell', 'command': 'cmd /c echo LUNA-42'})
        assert via_args.startswith('exit ') and via_string.startswith('exit ')
        assert via_args.split(':', 1)[0] == via_string.split(':', 1)[0]
        assert 'LUNA-42' in via_args and 'LUNA-42' in via_string

    def test_args_blocked_command_refused(self, monkeypatch):
        _configured_gate(approval='shell')
        agent, _ = _agent_with_driver(monkeypatch)
        out = agent._execute({'action': 'shell', 'args': ['cmd', '/c', 'format', 'C:']})
        assert out.startswith('BLOCKED')

    def test_args_denied_without_live_approval(self, monkeypatch):
        _configured_gate()
        agent, _ = _agent_with_driver(monkeypatch)
        out = agent._execute({'action': 'shell', 'args': ['cmd', '/c', 'echo', 'x']})
        assert 'DENIED by central permissions' in out

    def test_args_validation(self, monkeypatch):
        _configured_gate(approval='shell')
        agent, _ = _agent_with_driver(monkeypatch)
        assert agent._execute({'action': 'shell', 'args': []}).startswith('refused')
        assert agent._execute({'action': 'shell',
                               'args': ['x'] * 17}).startswith('refused')
        assert agent._execute({'action': 'shell',
                               'args': ['cmd', 5]}).startswith('refused')


# ---------------------------------------------------------------------------
# D-04 — تحذير المرور الانتقالي + fail-closed عند خلل البوابة
# ---------------------------------------------------------------------------

class TestD04AndFailClosed:
    def test_no_gate_user_pass_warns_once(self, monkeypatch, caplog):
        monkeypatch.setattr(luna_gate, '_warned_no_gate_user', False)
        luna_gate.configure(None)
        with caplog.at_level(logging.WARNING, logger='luna_gate'):
            luna_gate.require('app_control', 'x', origin='user')
            luna_gate.require('app_control', 'y', origin='user')
        warnings = [r for r in caplog.records
                    if r.levelno == logging.WARNING and 'transitional D-04' in r.getMessage()]
        assert len(warnings) == 1

    def test_agent_origin_still_fail_closed_without_gate(self):
        luna_gate.configure(None)
        with pytest.raises(PermissionDenied):
            luna_gate.require('app_control', 'x', origin='agent')

    @pytest.mark.parametrize('origin', ['remote', 'background', 'system', '', None])
    def test_non_user_origins_fail_closed_without_gate(self, origin):
        luna_gate.configure(None)
        with pytest.raises(PermissionDenied):
            luna_gate.require('network', 'sensitive operation', origin=origin)
        assert luna_gate.allow('network', 'sensitive operation', origin=origin) is False

    def test_explicit_user_origin_keeps_documented_transition_without_gate(self):
        luna_gate.configure(None)
        assert luna_gate.allow('app_control', 'user initiated action', origin='user') is True
        luna_gate.require('app_control', 'user initiated action', origin='user')

    def test_origin_object_cannot_impersonate_direct_user(self):
        class PretendsToBeUser:
            def __eq__(self, other):
                return other == 'user'

        luna_gate.configure(None)
        fake_origin = PretendsToBeUser()
        with pytest.raises(PermissionDenied):
            luna_gate.require('network', 'sensitive operation', origin=fake_origin)
        assert luna_gate.allow('network', 'sensitive operation', origin=fake_origin) is False

        configured_gate = ExecutionGate(PermissionManager())
        luna_gate.configure(configured_gate)
        assert configured_gate.check('network', 'sensitive operation', fake_origin) is False
        with pytest.raises(PermissionDenied):
            luna_gate.require('network', 'sensitive operation', origin=fake_origin)

    def test_broken_permission_manager_fails_closed(self):
        """خلل داخل مدير الصلاحيات = رفض، لا تنفيذ حساس بلا حماية."""
        class _Broken(PermissionManager):
            def is_allowed(self, permission, description=None):
                raise RuntimeError('boom')

        gate = ExecutionGate(_Broken())
        assert gate.check('app_control', 'x', origin='agent') is False
        with pytest.raises(PermissionDenied):
            gate.require('app_control', 'x', origin='agent')
