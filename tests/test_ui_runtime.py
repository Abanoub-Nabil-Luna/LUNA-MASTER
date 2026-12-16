"""Regression tests for the application-level UI interaction runtime."""
from __future__ import annotations

import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from modules.ui.runtime import UiInteractionRuntime, UiRuntimeClosedError


def test_runtime_routes_palette_commands_through_action_dispatcher():
    runtime = UiInteractionRuntime()
    calls = []
    rows = runtime.bind_commands([
        {
            "section": "التنقل",
            "label": "فتح المشاريع",
            "hint": "Ctrl+P",
            "run": lambda: calls.append("projects"),
        }
    ])

    assert rows[0]["action_id"].startswith("palette:")
    assert runtime.actions.get(rows[0]["action_id"]).title == "فتح المشاريع"
    rows[0]["run"]()
    assert calls == ["projects"]
    assert runtime.snapshot()["palette_actions"] == 1
    runtime.shutdown()


def test_runtime_refresh_replaces_callback_without_duplicate_action_ids():
    runtime = UiInteractionRuntime()
    calls = []
    first = runtime.bind_commands([
        {"section": "عام", "label": "تشغيل", "run": lambda: calls.append("old")}
    ])
    second = runtime.bind_commands([
        {"section": "عام", "label": "تشغيل", "run": lambda: calls.append("new")}
    ])

    assert first[0]["action_id"] == second[0]["action_id"]
    assert len(runtime.actions.find(visible_only=False)) == 1
    second[0]["run"]()
    assert calls == ["new"]
    runtime.shutdown()


def test_runtime_removes_commands_that_disappear_from_the_palette():
    runtime = UiInteractionRuntime()
    old = runtime.bind_commands([
        {"section": "عام", "label": "قديم", "run": lambda: None}
    ])[0]["action_id"]
    runtime.bind_commands([
        {"section": "عام", "label": "جديد", "run": lambda: None}
    ])
    assert old not in {item.action_id for item in runtime.actions.find(visible_only=False)}
    assert runtime.snapshot()["palette_actions"] == 1
    runtime.shutdown()


def test_runtime_enforces_permission_policy_before_callback():
    calls = []
    runtime = UiInteractionRuntime(permission_check=lambda _spec: False)
    rows = runtime.bind_commands([
        {"section": "عام", "label": "مقيّد", "run": lambda: calls.append("ran")}
    ])
    blocked = []
    runtime.dispatcher.action_blocked.connect(lambda action_id, reason: blocked.append((action_id, reason)))

    rows[0]["run"]()
    assert calls == []
    assert blocked and blocked[0][0] == rows[0]["action_id"]
    runtime.shutdown()


def test_invalid_command_batch_does_not_replace_existing_actions():
    runtime = UiInteractionRuntime()
    existing = runtime.bind_commands([
        {"section": "عام", "label": "موجود", "run": lambda: None}
    ])[0]["action_id"]
    with pytest.raises(ValueError):
        runtime.bind_commands([
            {"section": "عام", "label": "ناقص", "run": lambda: None},
            {"section": "عام", "label": "", "run": lambda: None},
        ])
    assert runtime.actions.get(existing).title == "موجود"
    runtime.shutdown()


def test_runtime_shutdown_is_idempotent_and_blocks_future_work():
    runtime = UiInteractionRuntime()
    assert runtime.shutdown() == 0
    assert runtime.shutdown() == 0
    assert runtime.closed is True
    with pytest.raises(UiRuntimeClosedError):
        runtime.bind_commands([])
    with pytest.raises(UiRuntimeClosedError):
        runtime.dispatch("missing")



def test_main_application_uses_runtime_for_command_palette_actions():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "from modules.ui.runtime import UiInteractionRuntime" in source
    assert "_ui_runtime = UiInteractionRuntime(window)" in source
    assert "return _ui_runtime.bind_commands(commands)" in source



def test_destructive_actions_require_explicit_confirmation_by_default():
    runtime = UiInteractionRuntime()
    calls = []
    rows = runtime.bind_commands([
        {
            "section": "نظام",
            "label": "إجراء حساس",
            "destructive": True,
            "run": lambda: calls.append("ran"),
        }
    ])
    blocked = []
    runtime.dispatcher.action_blocked.connect(lambda action_id, reason: blocked.append(reason))
    rows[0]["run"]()
    assert calls == []
    assert blocked
    runtime.shutdown()


def test_destructive_actions_can_use_an_injected_confirmation_policy():
    runtime = UiInteractionRuntime(confirmation=lambda _spec: True)
    calls = []
    rows = runtime.bind_commands([
        {
            "section": "نظام",
            "label": "إجراء حساس",
            "confirmation": "تأكيد التنفيذ",
            "run": lambda: calls.append("confirmed"),
        }
    ])
    rows[0]["run"]()
    assert calls == ["confirmed"]
    runtime.shutdown()


def test_main_shuts_down_runtime_when_qt_application_exits():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "app.aboutToQuit.connect(_ui_runtime.shutdown)" in source
