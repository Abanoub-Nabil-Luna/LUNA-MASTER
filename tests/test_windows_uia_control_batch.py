# -*- coding: utf-8 -*-
"""دفعة تحكم UIA الموسعة: أداة screen_send_keys وصدق سجلات القدرات.

- عقد المصدر: send_keys في loky_windows_native عبر البوابة المركزية app_control.
- سلوك فعلي على Windows (fake pywinauto): البوابة + حظر Alt+F4 + حدود الطول.
- صدق السجلات: صفا pywinauto/windows_mcp يعكسان التحكم المربوط فعلًا.
"""
from __future__ import annotations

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


# --------------------------------------------------------------------------- عقد المصدر

def test_send_keys_source_contract_is_gated_and_honest():
    source = (ROOT / 'modules' / 'core' / 'agents' / 'loky_windows_native.py').read_text(encoding='utf-8')
    assert 'def send_keys' in source
    assert "_require_gate('computer_input', f'UIA send_keys: {self._title}')" in source
    assert 'windows_native_send_keys' in source
    assert 'verification=not_checked' in source
    assert 'Alt+F4' in source


def test_screen_send_keys_tool_is_wired_with_confirmation():
    source = (ROOT / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
    assert 'def screen_send_keys(args):' in source
    assert "Tool('screen_send_keys'" in source
    assert "screen_send_keys, risk='write', always_confirm=True" in source
    assert '_require_screen_local()' in source


def test_capability_records_reflect_wired_uia_control():
    source = (ROOT / 'modules' / 'core' / 'core_foundation' / 'luna_capability_runtime.py').read_text(encoding='utf-8')
    assert 'أدوات screen_*' in source
    assert 'loky_windows_native' in source
    hub = (ROOT / 'modules' / 'core' / 'integrations' / 'luna_integrations.py').read_text(encoding='utf-8')
    assert 'يمر عبر أدوات screen_*' in hub


# --------------------------------------------------------------------------- سلوك (Windows فقط)

@pytest.fixture()
def fake_uia(monkeypatch):
    if sys.platform != 'win32':
        pytest.skip('طبقة التحكم الأصلي تقفل نفسها خارج Windows بالتصميم — السلوك يُختبر على Windows فقط')

    class _Win:
        def __init__(self):
            self._active = False
            self.typed = []

        def window_text(self):
            return 'محرر النصوص'

        @property
        def element_info(self):
            info = types.SimpleNamespace()
            info.control_type = 'Window'
            info.automation_id = ''
            info.process_id = 99
            return info

        def children(self):
            return []

        def set_focus(self):
            self._active = True

        def type_keys(self, keys):
            self.typed.append(keys)

    win = _Win()

    class _FakeDesktop:
        def __init__(self, backend=None):
            pass

        def windows(self):
            return [win]

    fake = types.ModuleType('pywinauto')
    fake.Desktop = _FakeDesktop
    monkeypatch.setitem(sys.modules, 'pywinauto', fake)
    return win


def test_send_keys_passes_central_gate_and_types_after_focus(fake_uia, monkeypatch):
    seen = {}

    def _allow(permission, description, origin='agent'):
        seen.update(permission=permission, origin=origin, description=description)

    monkeypatch.setattr(luna_gate, 'require', _allow)
    result = W.WindowsNativeControl('محرر النصوص').send_keys('^s')

    assert result.startswith('send_keys:')
    assert 'verification=not_checked' in result
    assert 're-inspect the window' in result
    assert seen['permission'] == 'app_control' and seen['origin'] == 'agent'
    assert fake_uia.typed == ['^s']
    assert fake_uia._active is True


def test_send_keys_denied_without_gate_approval(fake_uia, monkeypatch):
    def _deny(*_args, **_kwargs):
        raise PermissionDenied('موافقة مرفوضة')

    monkeypatch.setattr(luna_gate, 'require', _deny)
    with pytest.raises(W.WindowsNativeError):
        W.WindowsNativeControl('محرر النصوص').send_keys('{ENTER}')


def test_send_keys_blocks_alt_f4_in_any_case(fake_uia):
    ctrl = W.WindowsNativeControl('محرر النصوص')
    with pytest.raises(W.WindowsNativeError, match='F4'):
        ctrl.send_keys('%{F4}')
    with pytest.raises(W.WindowsNativeError, match='F4'):
        ctrl.send_keys('%{f4}')


def test_send_keys_rejects_empty_and_oversized_sequences(fake_uia):
    ctrl = W.WindowsNativeControl('محرر النصوص')
    with pytest.raises(W.WindowsNativeError):
        ctrl.send_keys('')
    with pytest.raises(W.WindowsNativeError, match='80'):
        ctrl.send_keys('a' * 81)
