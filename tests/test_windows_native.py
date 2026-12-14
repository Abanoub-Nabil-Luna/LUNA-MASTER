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
    # The native COM boundary is replaced below with a fake pywinauto module;
    # these contract tests are therefore portable and do not need a Windows runner.
    monkeypatch.setattr(W, "is_available", lambda: (True, ""))
    class _Child:
        def __init__(self, title, ctype):
            self._title = title
            self._ctype = ctype
            self._is_password = False
            self._focused = False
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

        def set_focus(self):
            self._focused = True

        def has_keyboard_focus(self):
            return self._focused

    _Child.invoked = []
    _Child.edited = []

    class _Win(_Child):
        def __init__(self, title, ctype):
            super().__init__(title, ctype)
            self._active = False
            self._show_state = 0

        def children(self):
            return [self._child]

        def set_focus(self):
            self._active = True

        def is_active(self):
            return self._active

        def minimize(self):
            self._show_state = 2

        def maximize(self):
            self._show_state = 1

        def restore(self):
            self._show_state = 0

        def get_show_state(self):
            return self._show_state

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
    assert password_field['title'] == '[حقل حساس محجوب]'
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
    # أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة)؛
    # مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
    main += '\n' + (ROOT / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
    assert "screen_local_view_enabled" in main
    assert "CAPABILITIES.enabled('screen_understanding')" in main
    assert "Tool('screen_inspect_window'" in main
    assert "Tool('screen_click'" in main
    assert "automation_id" in main
    assert "memory_auto_consent" in main
    assert "MEMORY_PLUS.observe(message, source='chat')" in main
    # خيار الذاكرة لكل رسالة يمر عبر composer_toggles والافتراضي يبقى إعداد المستخدم.
    assert "_ComposerToggles.memory_enabled(" in main
    assert "PARTIAL_FEATURES.state.get('memory_auto_consent', False))" in main
    assert "memory_context = HUB.context_for(message, limit=3)" in main




def test_mutating_ui_actions_disclose_their_verification_level():
    source = (ROOT / 'modules' / 'core' / 'agents' / 'loky_windows_native.py').read_text(encoding='utf-8')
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
    assert row["title"] == "[حقل حساس محجوب]"
    assert "sk-1234567890" not in repr(row)


def test_activate_window_requires_central_gate_and_reports_readback(fake_uia, monkeypatch):
    seen = {}

    def _allow(permission, description, origin='agent'):
        seen.update(permission=permission, origin=origin, description=description)

    monkeypatch.setattr(luna_gate, 'require', _allow)
    result = W.WindowsNativeControl('محرر النصوص').activate_window()

    assert result.endswith('verification=verified')
    assert seen['permission'] == 'app_control' and seen['origin'] == 'agent'


def test_focus_element_sets_real_keyboard_focus_and_uses_gate(fake_uia, monkeypatch):
    seen = []
    monkeypatch.setattr(luna_gate, 'require', lambda permission, description, origin='agent': seen.append(
        (permission, description, origin)
    ))

    result = W.WindowsNativeControl('محرر النصوص').focus_element([{'title': 'زر الحفظ'}])

    assert result.endswith('verification=verified')
    assert seen and seen[0][0] == 'app_control' and seen[0][2] == 'agent'
    assert fake_uia._child.has_keyboard_focus()


@pytest.mark.parametrize(('action', 'expected_state'), [
    ('minimize', 2), ('maximize', 1), ('restore', 0),
])
def test_window_state_actions_are_allowlisted_gated_and_verified(fake_uia, monkeypatch, action, expected_state):
    calls = []
    monkeypatch.setattr(luna_gate, 'require', lambda permission, description, origin='agent': calls.append(
        (permission, origin)
    ))

    result = W.WindowsNativeControl('محرر النصوص').set_window_state(action)

    assert result.endswith('verification=verified')
    assert fake_uia._show_state == expected_state
    assert calls == [('app_control', 'agent')]


def test_window_state_refuses_close_and_arbitrary_actions(fake_uia):
    with pytest.raises(W.WindowsNativeError, match='minimize'):
        W.WindowsNativeControl('محرر النصوص').set_window_state('close')
    with pytest.raises(W.WindowsNativeError):
        W.WindowsNativeControl('محرر النصوص').set_window_state('powershell')


def test_ambiguous_partial_window_title_is_refused(fake_uia, monkeypatch):
    fake = sys.modules['pywinauto']
    first_desktop = fake.Desktop

    class _DuplicateDesktop:
        def __init__(self, backend=None):
            pass

        def windows(self):
            duplicate = first_desktop(backend='uia').windows()[0]
            other = type(duplicate)('نسخة أخرى محرر النصوص', 'Window')
            other._child = duplicate._child
            return [duplicate, other]

    monkeypatch.setattr(fake, 'Desktop', _DuplicateDesktop)
    with pytest.raises(W.WindowsNativeError, match='أكثر من نافذة'):
        W.WindowsNativeControl('محرر النصوص').walk(max_depth=1)


def test_resolve_refuses_ambiguous_controls_instead_of_picking_the_first(fake_uia):
    original = fake_uia._child
    duplicate = type(original)("زر حفظ آخر", "Button")
    fake_uia.children = lambda: [original, duplicate]
    ctrl = W.WindowsNativeControl("مستند - محرر النصوص")
    with pytest.raises(W.WindowsNativeError, match="أكثر من عنصر"):
        ctrl.invoke([{"control_type": "Button"}])


def test_resolve_prefers_exact_title_only_when_it_is_unique(fake_uia, monkeypatch):
    original = fake_uia._child
    duplicate = type(original)("زر الحفظ الإضافي", "Button")
    fake_uia.children = lambda: [original, duplicate]
    monkeypatch.setattr(luna_gate, "require", lambda *args, **kwargs: None)
    result = W.WindowsNativeControl("مستند - محرر النصوص").invoke([{"title": "زر الحفظ"}])
    assert result.startswith("invoked:")


def test_sensitive_control_labels_are_redacted_and_block_text_entry(fake_uia, monkeypatch):
    fake_uia._child._title = "OTP verification code"
    fake_uia._child._is_password = False
    monkeypatch.setattr(luna_gate, "require", lambda *args, **kwargs: pytest.fail("gate must not run"))
    ctrl = W.WindowsNativeControl("مستند - محرر النصوص")
    row = ctrl.walk(max_depth=2)["children"][0]
    assert row["title"] == "[حقل حساس محجوب]"
    with pytest.raises(W.WindowsNativeError, match="بيانات حساسة"):
        ctrl.set_text([{"automation_id": "saveButton"}], "123456")


def test_edit_and_document_values_are_never_read_from_uia(fake_uia):
    child = fake_uia._child
    child._ctype = "Edit"
    child._title = "private user content"
    child.get_value = lambda: pytest.fail("get_value must never be called during inspection")
    child.window_text = lambda: pytest.fail("window_text must never be called for editable controls")
    row = W.WindowsNativeControl("مستند - محرر النصوص").walk(max_depth=2)["children"][0]
    assert row["title"] == "[قيمة الحقل غير مقروءة]"


def test_actions_refuse_disabled_or_hidden_controls_before_consuming_approval(fake_uia, monkeypatch):
    child = fake_uia._child
    child.is_enabled = lambda: False
    gate_calls = []
    monkeypatch.setattr(luna_gate, "require", lambda *args, **kwargs: gate_calls.append(args))
    with pytest.raises(W.WindowsNativeError, match="غير مفعّل"):
        W.WindowsNativeControl("مستند - محرر النصوص").invoke([{"automation_id": "saveButton"}])
    assert gate_calls == []


def test_resolve_refuses_excessive_children_instead_of_silently_truncating(fake_uia):
    child = fake_uia._child
    fake_uia.children = lambda: [child] * 201
    with pytest.raises(W.WindowsNativeError, match="أكثر من 200"):
        W.WindowsNativeControl("مستند - محرر النصوص").invoke([{"automation_id": "saveButton"}])
