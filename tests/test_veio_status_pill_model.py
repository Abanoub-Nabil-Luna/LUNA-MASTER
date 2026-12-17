# -*- coding: utf-8 -*-
"""اختبارات نموذج الشارة (veio_status_pill_model) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_status_pill_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_status_pill_model", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_ok_pill(mod):
    result = mod.build_pill("ok")
    assert result == {"state": "ok", "label": "سليم", "tone": "green", "text": "سليم"}


def test_pill_with_count(mod):
    result = mod.build_pill("warn", 3)
    assert result["text"] == "تحذير (3)"
    assert result["tone"] == "amber"


def test_count_zero_shown(mod):
    assert mod.build_pill("error", 0)["text"] == "خطأ (0)"


def test_tone_table_exact(mod):
    assert mod.tone_for_state("info") == "blue"
    assert mod.tone_for_state("idle") == "gray"
    assert mod.tone_for_state("error") == "red"


def test_tone_matches_table(mod):
    for state in mod.STATE_TABLE:
        assert mod.tone_for_state(state) == mod.STATE_TABLE[state]["tone"]


def test_sorted_states_deterministic(mod):
    first = mod.sorted_states()
    second = mod.sorted_states()
    assert first == second
    assert len(first) == 5
    assert first == sorted(first)


def test_unknown_state_message_lists_allowed(mod):
    with pytest.raises(mod.StatusPillError) as excinfo:
        mod.build_pill("boom")
    assert "غير معروفة" in str(excinfo.value)
    assert "ok" in str(excinfo.value)


def test_reject_negative_count(mod):
    with pytest.raises(mod.StatusPillError):
        mod.build_pill("ok", -1)


def test_reject_bool_count(mod):
    with pytest.raises(mod.StatusPillError):
        mod.build_pill("ok", True)


def test_reject_non_string_state(mod):
    with pytest.raises(mod.StatusPillError):
        mod.build_pill(7)


def test_error_is_value_error(mod):
    assert issubclass(mod.StatusPillError, ValueError)
