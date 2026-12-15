from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "ui"))

from composer_chip_state import ComposerChipState  # noqa: E402


def test_team_request_is_consumed_once_and_reset():
    state = ComposerChipState()
    assert state.toggle_team() is True

    assert state.consume_team_request() is True
    assert state.team_enabled is False
    assert state.consume_team_request() is False


def test_after_send_also_clears_team_request():
    state = ComposerChipState()
    state.toggle_team()

    state.after_send()

    assert state.team_enabled is False
    assert state.consume_team_request() is False


def test_memory_request_is_consumed_once_and_restores_default():
    state = ComposerChipState(memory_default=True)
    assert state.toggle_memory() is False

    assert state.consume_memory_request() is False
    assert state.memory_enabled is True
    assert state.consume_memory_request() is True


def test_memory_request_restores_false_user_default():
    state = ComposerChipState(memory_default=False)
    assert state.memory_enabled is False
    assert state.toggle_memory() is True

    assert state.consume_memory_request() is True
    assert state.memory_enabled is False


def test_after_send_restores_memory_and_team_defaults():
    state = ComposerChipState(memory_default=True)
    state.toggle_memory()
    state.toggle_team()

    state.after_send()

    assert state.memory_enabled is True
    assert state.team_enabled is False
