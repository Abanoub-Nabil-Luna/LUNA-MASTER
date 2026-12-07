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

        def window_text(self):
            return self._title

        @property
        def element_info(self):
            ei = types.SimpleNamespace()
            ei.control_type = self._ctype
            return ei

        def invoke(self):
            _Child.invoked.append(self._title)

        def set_edit_text(self, text):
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
