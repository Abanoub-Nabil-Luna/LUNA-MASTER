from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_computer_agent import ComputerAgent  # noqa: E402


class SafeFakeDriver:
    def escape_held(self):
        return False


def make_agent(monkeypatch, vision, *, confirm=None, lifecycle=None):
    agent = ComputerAgent(
        driver=SafeFakeDriver(),
        vision=vision,
        confirm=confirm or (lambda _question: False),
        lifecycle=lifecycle,
        max_steps=4,
        max_seconds=30,
    )
    agent._snapshot = lambda: (b"local-test-frame", "stable-frame-digest")
    monkeypatch.setattr("loky_computer_agent.time.sleep", lambda *_args: None)
    return agent


def test_task_lifecycle_reports_observe_reason_and_complete_without_prompt_content(monkeypatch):
    events = []
    agent = make_agent(
        monkeypatch,
        lambda *_args, **_kwargs: json.dumps({
            "action": "done",
            "summary": "PRIVATE_TASK_TEXT_SHOULD_NOT_ENTER_THE_HUD",
            "evidence": "PRIVATE_EVIDENCE_SHOULD_NOT_ENTER_THE_HUD",
        }),
        lifecycle=events.append,
    )

    result = agent.run("PRIVATE_USER_TASK_SHOULD_NOT_ENTER_THE_HUD")

    assert result.startswith("✅")
    assert [event["stage"] for event in events] == [
        "starting", "observing", "reasoning", "completed"
    ]
    serialized = json.dumps(events, ensure_ascii=False)
    assert "PRIVATE_TASK_TEXT" not in serialized
    assert "PRIVATE_EVIDENCE" not in serialized
    assert "PRIVATE_USER_TASK" not in serialized
    assert all("screenshot" not in event and "text" not in event for event in events)
    assert events[-1]["progress"] == 1.0


def test_task_lifecycle_reports_action_execution_and_verification(monkeypatch):
    events = []
    replies = iter([
        {"action": "click", "x": 500, "y": 500, "target": "safe button"},
        {"action": "done", "summary": "ok"},
    ])
    agent = make_agent(
        monkeypatch,
        lambda *_args, **_kwargs: json.dumps(next(replies)),
        lifecycle=events.append,
    )
    agent._execute = lambda _action: "clicked"

    agent.run("open the settings panel")

    stages = [event["stage"] for event in events]
    assert "executing" in stages
    assert "verifying" in stages
    executing = next(event for event in events if event["stage"] == "executing")
    assert executing["action"] == "click"
    assert "target" not in executing


def test_sensitive_step_waits_for_user_approval_and_reports_only_action_kind(monkeypatch):
    events = []
    confirmations = []
    command = "PRIVATE_SHELL_COMMAND_SHOULD_NOT_ENTER_THE_HUD"
    agent = make_agent(
        monkeypatch,
        lambda *_args, **_kwargs: json.dumps({
            "action": "shell",
            "command": command,
            "thought": "run a shell command",
        }),
        confirm=lambda question: confirmations.append(question) or False,
        lifecycle=events.append,
    )

    result = agent.run("do a sensitive operation")

    assert result.startswith("⚠️")
    assert confirmations
    awaiting = next(event for event in events if event["stage"] == "awaiting_approval")
    assert awaiting["action"] == "shell"
    assert awaiting["step"] == 1
    assert command not in json.dumps(events)
    assert events[-1]["stage"] == "stopped"


def test_lifecycle_callback_failure_never_interrupts_task(monkeypatch):
    def broken(_event):
        raise RuntimeError("UI is gone")

    agent = make_agent(
        monkeypatch,
        lambda *_args, **_kwargs: json.dumps({"action": "done", "summary": "ok"}),
        lifecycle=broken,
    )
    assert agent.run("finish safely").startswith("✅")
