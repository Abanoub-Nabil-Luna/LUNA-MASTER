# -*- coding: utf-8 -*-
"""اختبارات نموذج مسجّل الاختصارات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_hotkey_recorder_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_hotkey_recorder_model", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _feed(recorder, events):
    results = []
    for event in events:
        results.append(recorder.feed(event))
    return results


def test_simple_key_captured(mod):
    recorder = mod.HotkeyRecorderModel()
    results = _feed(recorder, [{"type": "down", "key": "F5"}])
    assert results[-1]["status"] == "captured"
    assert results[-1]["combo"] == "f5"
    assert recorder.is_done is True


def test_modifiers_ordered_canonically(mod):
    recorder = mod.HotkeyRecorderModel()
    results = _feed(recorder, [
        {"type": "down", "key": "Shift"},
        {"type": "down", "key": "CTRL"},
        {"type": "down", "key": "s"},
    ])
    assert results[-1]["combo"] == "ctrl+shift+s"


def test_duplicate_modifier_ignored(mod):
    recorder = mod.HotkeyRecorderModel()
    results = _feed(recorder, [
        {"type": "down", "key": "ctrl"},
        {"type": "down", "key": "ctrl"},
        {"type": "down", "key": "k"},
    ])
    assert results[-1]["combo"] == "ctrl+k"


def test_modifier_up_ignored_during_recording(mod):
    recorder = mod.HotkeyRecorderModel()
    results = _feed(recorder, [
        {"type": "down", "key": "alt"},
        {"type": "up", "key": "alt"},
        {"type": "down", "key": "F4"},
    ])
    assert results[-1]["combo"] == "alt+f4"


def test_escape_cancels(mod):
    recorder = mod.HotkeyRecorderModel()
    results = _feed(recorder, [{"type": "down", "key": "ctrl"}, {"type": "down", "key": "Escape"}])
    assert results[-1]["status"] == "cancel"
    assert recorder.is_done is True


def test_second_primary_rejected(mod):
    recorder = mod.HotkeyRecorderModel()
    recorder.feed({"type": "down", "key": "a"})
    with pytest.raises(mod.RecorderError):
        recorder.feed({"type": "down", "key": "b"})


def test_primary_cannot_be_modifier(mod):
    recorder = mod.HotkeyRecorderModel()
    with pytest.raises(mod.RecorderError):
        recorder.feed({"type": "down", "key": "ctrl"})


def test_after_done_rejected(mod):
    recorder = mod.HotkeyRecorderModel()
    recorder.feed({"type": "down", "key": "x"})
    with pytest.raises(mod.RecorderError):
        recorder.feed({"type": "down", "key": "y"})


def test_event_validation(mod):
    recorder = mod.HotkeyRecorderModel()
    for bad in ("down", 42, None, {}):
        with pytest.raises(mod.RecorderError):
            recorder.feed(bad)
    with pytest.raises(mod.RecorderError):
        recorder.feed({"type": "hold", "key": "a"})
    with pytest.raises(mod.RecorderError):
        recorder.feed({"type": "down", "key": ""})


def test_normalize_key(mod):
    assert mod.normalize_key("  F5 ") == "f5"
    for bad in ("", 42, None, "مفتاح\u0001"):
        with pytest.raises(mod.RecorderError):
            mod.normalize_key(bad)


def test_snapshot_shape(mod):
    recorder = mod.HotkeyRecorderModel()
    recorder.feed({"type": "down", "key": "ctrl"})
    snapshot = recorder.snapshot()
    assert snapshot == {"modifiers": ["ctrl"], "primary": None, "done": False}
