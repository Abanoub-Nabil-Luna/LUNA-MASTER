from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from loky_computer_agent import AgentError, list_computer_monitors


class FakeMSS:
    def __init__(self):
        self.monitors = [
            {"left": 0, "top": 0, "width": 3200, "height": 1800},
            {"left": 0, "top": 0, "width": 1920, "height": 1080, "is_primary": True},
            {"left": 1920, "top": 200, "width": 1280, "height": 720, "is_primary": False},
        ]
        self.closed = False

    def close(self):
        self.closed = True


def test_monitor_listing_includes_virtual_and_physical_displays(monkeypatch):
    import types
    fake = FakeMSS()
    monkeypatch.setitem(sys.modules, "mss", types.SimpleNamespace(mss=lambda: fake))
    rows = list_computer_monitors()
    assert [row["index"] for row in rows] == [0, 1, 2]
    assert rows[0]["is_virtual"] is True
    assert rows[2]["left"] == 1920
    assert rows[1]["is_primary"] is True


def test_main_wires_monitor_selection_and_per_task_image_consent():
    main = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "agent_monitor_combo = QComboBox()" in main
    assert "refresh_agent_monitors()" in main
    assert "ComputerAgentWorker(task, api_key, monitor_index=selected_index," in main
    assert "_confirm_dialog(consent)" in main
    assert "computer_agent_monitor_index" in main


def test_multi_monitor_coordinate_validation_is_present():
    source = (CORE / "agents" / "loky_computer_agent.py").read_text(encoding="utf-8")
    assert "def _point(self, x: int, y: int)" in source
    assert "فراغ بين الشاشات" in source
    assert "SetCursorPos" in source
    assert "def close(self)" in source
