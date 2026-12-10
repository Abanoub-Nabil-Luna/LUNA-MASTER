# -*- coding: utf-8 -*-
"""اختبارات طبقة التحكم الأصلية: بوابة مفتوحة الفشل + مسارات قراءة/تنفيذ."""
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import luna_gate  # noqa: E402
from modules.foundation.permissions import PermissionDenied  # noqa: E402

import loky_windows_native as W  # noqa: E402


@pytest.fixture()
def fake_uia(monkeypatch):
    class _Child:
        def __init__(self, title, ctype):
            self._title = title
            self._ctype = ctype
            self._is_password = False
            self._value = ""

        def window_text(self):
            return self._title

        @property
        def element_info(self):
            ei = types.SimpleNamespace()
            ei.control_type = self._ctype
            ei.automation_id = 'saveButton'
            ei.is_password = self._is_password
            return ei

        def rectangle(self):
            return types.SimpleNamespace(left=10, top=20, right=110, bottom=60)

        def is_enabled(self):
            return True

        def is_visible(self):
            return True

        def invoke(self):
            _Child.invoked.append(self._title)

        def get_value(self):
            return self._value

        def set_edit_text(self, text):
            self._value = text
            _Child.edited.append((self._title, text))

    _Child.invoked = []
    _Child.edited = []

    class _Win(_Child):
        def children(self):
            return [self._child]

    win = _Win('مستند - محرر النصوص', 'Window')
    win._child = _Child('زر الحفظ', 'Button')

    class _FakeDesktop:
        def __init__(self, backend=None):
            pass

        def windows(self):
            return [win]

    fake = types.ModuleType('pywinauto')
    fake.Desktop = _FakeDesktop
    monkeypatch.setitem(sys.modules, 'pywinauto', fake)
    return win


def test_list_windows_with_fake_uia(fake_uia):
    wins = W.list_windows()
    assert wins and 'محرر النصوص' in wins[0]['title']


def test_walk_returns_tree(fake_uia):
    ctrl = W.WindowsNativeControl('محرر النصوص')
    tree = ctrl.walk(max_depth=2)
    assert tree['children'] and tree['children'][0]['title'] == 'زر الحفظ'


def test_invoke_denied_without_gate_approval(fake_uia, monkeypatch):
    def _deny(permission, description, origin='agent'):
        raise PermissionDenied('موافقة مرفوضة')
    monkeypatch.setattr(luna_gate, 'require', _deny)
    ctrl = W.WindowsNativeControl('محرر النصوص')
    with pytest.raises(W.WindowsNativeError):
        ctrl.invoke([{'title': 'زر الحفظ'}])



def test_set_text_reads_back_value_before_reporting_verified(fake_uia, monkeypatch):
    seen = {}

    def _allow(permission, description, origin='agent'):
        seen['permission'] = permission
        seen['origin'] = origin

    monkeypatch.setattr(luna_gate, 'require', _allow)
    ctrl = W.WindowsNativeControl('محرر النصوص')
    result = ctrl.set_text([{'title': 'زر الحفظ'}], 'نص تجريبي')

    assert result.endswith('verification=verified')
    assert seen['permission'] == 'app_control' and seen['origin'] == 'agent'


def test_set_text_reports_mismatch_without_echoing_entered_text(fake_uia, monkeypatch):
    def _allow(permission, description, origin='agent'):
        return None

    monkeypatch.setattr(luna_gate, 'require', _allow)
    fake_uia._child._value = 'قيمة قديمة'
    fake_uia._child.set_edit_text = lambda _text: None
    ctrl = W.WindowsNativeControl('محرر النصوص')
    result = ctrl.set_text([{'title': 'زر الحفظ'}], 'نص خاص لا يجب عرضه')

    assert result.endswith('verification=mismatch')
    assert 'نص خاص لا يجب عرضه' not in result


def test_set_text_reports_unavailable_when_uia_cannot_read_value(fake_uia, monkeypatch):
    def _allow(permission, description, origin='agent'):
        return None

    monkeypatch.setattr(luna_gate, 'require', _allow)
    fake_uia._child.get_value = lambda: (_ for _ in ()).throw(RuntimeError('not supported'))
    ctrl = W.WindowsNativeControl('محرر النصوص')
    result = ctrl.set_text([{'title': 'زر الحفظ'}], 'نص جديد')

    assert result.endswith('verification=unavailable')


def test_invoke_explicitly_requests_follow_up_verification(fake_uia, monkeypatch):
    def _allow(permission, description, origin='agent'):
        return None

    monkeypatch.setattr(luna_gate, 'require', _allow)
    ctrl = W.WindowsNativeControl('محرر النصوص')
    result = ctrl.invoke([{'title': 'زر الحفظ'}])

    assert result.startswith('invoked:')
    assert 'verification=not_checked' in result
    assert 're-inspect the window' in result

def test_invoke_passes_gate_and_executes(fake_uia, monkeypatch):
    seen = {}

    def _allow(permission, description, origin='agent'):
        seen['permission'] = permission
        seen['origin'] = origin
    monkeypatch.setattr(luna_gate, 'require', _allow)
    ctrl = W.WindowsNativeControl('محرر النصوص')
    result = ctrl.invoke([{'title': 'زر الحفظ'}])
    assert result.startswith('invoked:')
    assert seen['permission'] == 'app_control' and seen['origin'] == 'agent'

def test_walk_includes_screen_bounds_and_automation_id(fake_uia):
    ctrl = W.WindowsNativeControl('محرر النصوص')
    tree = ctrl.walk(max_depth=2)
    button = tree['children'][0]
    assert button['automation_id'] == 'saveButton'
    assert button['bounds'] == {
        'left': 10, 'top': 20, 'right': 110, 'bottom': 60, 'width': 100, 'height': 40
    }
    assert button['enabled'] is True and button['visible'] is True


def test_password_fields_are_redacted_and_cannot_be_written(fake_uia):
    fake_uia._child._title = 'do-not-leak-this-password'
    fake_uia._child._is_password = True
    fake_uia._child._ctype = 'Edit'
    ctrl = W.WindowsNativeControl('محرر النصوص')
    tree = ctrl.walk(max_depth=2)
    password_field = tree['children'][0]
    assert password_field['is_password'] is True
    assert password_field['title'] == '[حقل كلمة مرور محجوب]'
    assert 'do-not-leak-this-password' not in repr(tree)
    with pytest.raises(W.WindowsNativeError, match='كلمة مرور'):
        ctrl.set_text([{'control_type': 'Edit', 'automation_id': 'saveButton'}], 'secret')


def test_element_bounds_resolves_a_bounded_focus_region(fake_uia):
    ctrl = W.WindowsNativeControl('محرر النصوص')
    bounds = ctrl.element_bounds([{'title': 'زر الحفظ'}])
    assert bounds['left'] == 10 and bounds['top'] == 20
    assert bounds['width'] == 100 and bounds['height'] == 40
    assert 'path' in bounds


def test_agent_tools_require_local_screen_consent_and_memory_opt_in():
    main = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert "screen_local_view_enabled" in main
    assert "CAPABILITIES.enabled('screen_understanding')" in main
    assert "Tool('screen_inspect_window'" in main
    assert "Tool('screen_click'" in main
    assert "automation_id" in main
    assert "memory_auto_consent" in main
    assert "MEMORY_PLUS.observe(message, source='chat')" in main
    assert "if PARTIAL_FEATURES.state.get('memory_auto_consent', False):" in main
    assert "memory_context = HUB.context_for(message, limit=3)" in main




def test_mutating_ui_actions_disclose_their_verification_level():
    source = (ROOT / 'modules' / 'core' / 'loky_windows_native.py').read_text(encoding='utf-8')
    assert "node.get_value()" in source
    assert "verification = 'verified'" in source
    assert "verification = 'mismatch'" in source
    assert "verification = 'unavailable'" in source
    assert "verification=not_checked" in source
    assert "'verification': verification" in source
    assert "'chars': len(value)" in source
    assert "set_text: {trail}; verification={verification}" in source

def test_sensitive_non_password_ui_values_are_redacted():
    secrets = [
        "API_KEY=sk-1234567890abcdefghijklmnop",
        "Authorization: Bearer abcdefghijklmnopqrstuvwxyz012345",
        "token: ghp_abcdefghijklmnopqrstuvwxyz012345",
        "client_secret = very-long-secret-value",
    ]
    for value in secrets:
        assert W._redact_sensitive_ui_text(value) == "[نص حساس محجوب]"

    assert W._redact_sensitive_ui_text("Open settings") == "Open settings"


def test_uia_element_record_redacts_secret_like_values_even_without_password_flag(fake_uia):
    fake_uia._child._title = "API_KEY=sk-1234567890abcdefghijklmnop"
    fake_uia._child._is_password = False
    ctrl = W.WindowsNativeControl("محرر النصوص")
    row = ctrl.walk(max_depth=2)["children"][0]
    assert row["title"] == "[نص حساس محجوب]"
    assert "sk-1234567890" not in repr(row)
