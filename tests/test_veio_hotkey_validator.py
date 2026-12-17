# -*- coding: utf-8 -*-
"""اختبارات مدقق اختصارات لوحة المفاتيح — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_hotkey_validator.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_hotkey_validator", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_canonical_form_orders_modifiers(mod):
    binding = mod.parse_hotkey("Shift+Ctrl+S")
    assert binding.canonical == "ctrl+shift+s"
    binding2 = mod.parse_hotkey("alt+ctrl+p")
    assert binding2.canonical == "ctrl+alt+p"


def test_function_and_named_keys_accepted(mod):
    assert mod.parse_hotkey("Ctrl+F5").key == "f5"
    assert mod.parse_hotkey("Alt+Enter").key == "enter"
    assert mod.parse_hotkey("Ctrl+Esc").key == "esc"


def test_reserved_system_combo_rejected(mod):
    with pytest.raises(mod.HotkeyError):
        mod.parse_hotkey("Ctrl+Alt+Delete")


def test_bare_key_rejected(mod):
    for bare in ("S", "F5", "Enter"):
        with pytest.raises(mod.HotkeyError):
            mod.parse_hotkey(bare)


def test_unknown_modifier_rejected(mod):
    with pytest.raises(mod.HotkeyError):
        mod.parse_hotkey("Hyper+S")


def test_duplicate_modifier_rejected(mod):
    with pytest.raises(mod.HotkeyError):
        mod.parse_hotkey("Ctrl+Ctrl+S")


def test_invalid_key_rejected(mod):
    for bad in ("Ctrl+F25", "Ctrl+F0", "Ctrl+Volume", "Ctrl+", "+", "", "Ctrl+.."):
        with pytest.raises(mod.HotkeyError):
            mod.parse_hotkey(bad)


def test_validate_bindings_finds_duplicates(mod):
    report = mod.validate_bindings(["Ctrl+S", "ctrl+s", "Ctrl+P"])
    assert report["valid"] == ["ctrl+s", "ctrl+p"]
    assert report["duplicates"] == ["ctrl+s"]
    assert report["count"] == 2


def test_validate_bindings_accepts_hotkey_objects(mod):
    binding = mod.parse_hotkey("Ctrl+K")
    report = mod.validate_bindings([binding, "Ctrl+K"])
    assert report["duplicates"] == ["ctrl+k"]


def test_validate_bindings_rejects_garbage(mod):
    with pytest.raises(mod.HotkeyError):
        mod.validate_bindings([42])
    with pytest.raises(mod.HotkeyError):
        mod.validate_bindings(["Ctrl+" + "بلا مفتاح"])


def test_binding_dict_shape(mod):
    payload = mod.parse_hotkey("Ctrl+Shift+P").to_dict()
    assert set(payload) == {"modifiers", "key", "canonical"}
    assert payload["modifiers"] == ["ctrl", "shift"]
