# -*- coding: utf-8 -*-
"""اختبارات آلة الحالات (luna_pausable_state_machine) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_pausable_state_machine.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_pausable_state_machine", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_states_count(mod):
    assert mod.STATES == ("playing", "paused", "stopped")


def test_playing_to_paused(mod):
    assert mod.can_transition("playing", "paused") is True


def test_playing_to_stopped(mod):
    assert mod.can_transition("playing", "stopped") is True


def test_paused_to_playing(mod):
    assert mod.can_transition("paused", "playing") is True


def test_paused_to_stopped(mod):
    assert mod.can_transition("paused", "stopped") is True


def test_stopped_to_playing(mod):
    assert mod.can_transition("stopped", "playing") is True


def test_stopped_to_paused_forbidden(mod):
    assert mod.can_transition("stopped", "paused") is False


def test_self_transition_forbidden(mod):
    assert mod.can_transition("playing", "playing") is False
    assert mod.can_transition("paused", "paused") is False
    assert mod.can_transition("stopped", "stopped") is False


def test_reject_unknown_from(mod):
    with pytest.raises(mod.StateMachineError):
        mod.can_transition("running", "paused")


def test_reject_unknown_to(mod):
    with pytest.raises(mod.StateMachineError):
        mod.can_transition("playing", "flying")


def test_message_lists_states(mod):
    with pytest.raises(mod.StateMachineError) as excinfo:
        mod.can_transition("paused", "hidden")
    assert "playing" in str(excinfo.value)


def test_reject_non_string(mod):
    with pytest.raises(mod.StateMachineError):
        mod.can_transition(1, "paused")


def test_error_is_value_error(mod):
    assert issubclass(mod.StateMachineError, ValueError)
