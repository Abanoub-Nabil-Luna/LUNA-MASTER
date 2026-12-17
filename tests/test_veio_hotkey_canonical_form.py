# -*- coding: utf-8 -*-
"""اختبارات صيغة الاختصارات (veio_hotkey_canonical_form) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_hotkey_canonical_form.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_hotkey_canonical_form", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_modifier_order_fixed(mod):
    assert mod.canonical_hotkey("shift+ctrl+p") == "Ctrl+Shift+P"


def test_casing_normalized(mod):
    assert mod.canonical_hotkey("CTRL+alt+F4") == "Ctrl+Alt+F4"


def test_single_letter_upper(mod):
    assert mod.canonical_hotkey("p") == "P"


def test_function_key(mod):
    assert mod.canonical_hotkey("f5") == "F5"


def test_named_keys(mod):
    assert mod.canonical_hotkey("ctrl+enter") == "Ctrl+Enter"
    assert mod.canonical_hotkey("esc") == "Esc"


def test_meta_alias(mod):
    assert mod.canonical_hotkey("win+r") == "Meta+R"
    assert mod.canonical_hotkey("cmd+q") == "Meta+Q"


def test_duplicate_modifier_merged(mod):
    assert mod.canonical_hotkey("ctrl+ctrl+p") == "Ctrl+P"


def test_control_alias(mod):
    assert mod.canonical_hotkey("control+s") == "Ctrl+S"


def test_parse_list_shape(mod):
    assert mod.parse_hotkey("shift+ctrl+p") == ["Ctrl", "Shift", "P"]


def test_is_canonical_true(mod):
    assert mod.is_canonical_hotkey("Ctrl+Shift+P") is True
    assert mod.is_canonical_hotkey("F5") is True


def test_is_canonical_false(mod):
    assert mod.is_canonical_hotkey("ctrl+p") is False
    assert mod.is_canonical_hotkey("Shift+Ctrl+P") is False


def test_reject_empty_part(mod):
    with pytest.raises(mod.HotkeyError):
        mod.canonical_hotkey("ctrl+")


def test_reject_double_plus(mod):
    with pytest.raises(mod.HotkeyError):
        mod.canonical_hotkey("ctrl++p")


def test_reject_two_terminal_keys(mod):
    with pytest.raises(mod.HotkeyError):
        mod.canonical_hotkey("ctrl+a+b")


def test_reject_modifiers_only(mod):
    with pytest.raises(mod.HotkeyError):
        mod.canonical_hotkey("ctrl+shift")


def test_reject_too_many_parts(mod):
    with pytest.raises(mod.HotkeyError):
        mod.canonical_hotkey("ctrl+alt+shift+meta+f+a")


def test_reject_unknown_word(mod):
    with pytest.raises(mod.HotkeyError):
        mod.canonical_hotkey("ctrl+banana")


def test_reject_non_string(mod):
    with pytest.raises(mod.HotkeyError):
        mod.canonical_hotkey(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.HotkeyError, ValueError)
