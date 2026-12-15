# -*- coding: utf-8 -*-
"""اختبارات عقد ربط أحداث Runtime بحالة الأفاتار — عقود مصدرية لربط main.py."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core" / "ui_support"))

from luna_avatar_behavior import avatar_state_for_runtime_event  # noqa: E402


def test_every_listed_runtime_moment_maps_to_an_avatar_state():
    moments = {
        "voice_listening": {"state": "listening"},
        "chat_started": {"state": "thinking"},
        "planning_team": {"state": "thinking"},
        "team_running": {"task_state": "working", "source": "agent_runtime"},
        "research_started": {"state": "thinking"},
        "file_reading": {"state": "thinking"},
        "browser_started": {"task_state": "working", "source": "tool_executor"},
        "computer_control_started": {"task_state": "working", "source": "tool_executor"},
        "providers_waiting": {"state": "thinking"},
        "approval_requested": {"task_state": "needs_approval", "source": "approval_queue",
                               "approval_state": "required"},
        "task_completed": {"task_state": "completed", "source": "agent_runtime"},
        "task_failed": {"task_state": "failed", "source": "agent_runtime"},
    }
    for event, expected in moments.items():
        assert avatar_state_for_runtime_event(event) == expected, event


def test_unknown_events_map_to_empty_dict_not_invented_states():
    assert avatar_state_for_runtime_event("made_up_event") == {}
    assert avatar_state_for_runtime_event(None) == {}
    assert avatar_state_for_runtime_event("") == {}


def test_mapped_sources_are_only_the_trusted_ones():
    trusted = {"agent_runtime", "tool_executor", "approval_queue"}
    for event in ("team_running", "team_completed", "team_failed", "browser_started",
                  "computer_control_started", "computer_control_finished",
                  "computer_control_failed", "approval_requested", "task_completed",
                  "task_failed", "task_cancelled"):
        mapped = avatar_state_for_runtime_event(event)
        assert mapped.get("source") in trusted, event


def test_main_wires_runtime_events_to_the_avatar_contract():
    pytest.importorskip("main_source")
    from main_source import main_source
    main = main_source()
    assert "def _notify_avatar_runtime_event(event_name):" in main
    assert "avatar_state_for_runtime_event" in main
    assert "_notify_avatar_runtime_event('team_running')" in main
    assert "_notify_avatar_runtime_event('browser_started')" in main
    assert "_notify_avatar_runtime_event('computer_control_started')" in main