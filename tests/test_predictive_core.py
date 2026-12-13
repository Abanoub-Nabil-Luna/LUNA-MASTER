"""اختبارات Predictive Core — تحليل مؤشرات وإنتاج اكتشافات مع حد أعلى للتذكيرات."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for entry in (ROOT, ROOT / "modules"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from modules.learning.predictive_core import PredictiveCore  # noqa: E402


class StubLifecycle:
    def __init__(self, events):
        self._events = events

    def events(self, task_id=None, limit=100):
        return self._events


class StubErrorLog:
    def __init__(self, text):
        self._text = text

    def tail(self, limit=20):
        return self._text


class StubEngine:
    def __init__(self):
        self.calls = []

    def add_reminder(self, message, date_time, time_zone=None, target_session_id=None):
        self.calls.append(message)
        return f"r{len(self.calls)}"


def _event(task_id, phase, mode="tools", at="2026-01-01T00:00:00+00:00"):
    return {"seq": 1, "task_id": task_id, "event": "state", "occurred_at": at,
            "state": {"mode": mode, "phase": phase}, "hash": "h"}


def test_scan_detects_repeated_task_failures():
    events = [_event(1, "failed", "tools"), _event(2, "failed", "tools"),
              _event(3, "failed", "tools"), _event(4, "completed", "computer")]
    core = PredictiveCore(task_lifecycle=StubLifecycle(events))
    findings = core.scan()
    keys = [f["key"] for f in findings]
    assert keys == ["task-fails:tools"]
    assert "اقتراح" in findings[0]["suggestion"] or findings[0]["suggestion"]


def test_scan_detects_long_blocked_task():
    old = (datetime.now(timezone.utc) - timedelta(hours=7)).isoformat()
    fresh = datetime.now(timezone.utc).isoformat()
    events = [_event(9, "blocked", at=old), _event(10, "blocked", at=fresh)]
    core = PredictiveCore(task_lifecycle=StubLifecycle(events))
    keys = [f["key"] for f in core.scan()]
    assert keys == ["blocked:9"]


def test_scan_detects_repeated_component_errors():
    text = "\n".join(
        f"[2026-01-01T00:0{i}:00+00:00] [veio.sandbox] boom {i}" for i in range(4)
    )
    core = PredictiveCore(error_log=StubErrorLog(text))
    keys = [f["key"] for f in core.scan()]
    assert keys == ["errors:veio.sandbox"]


def test_scan_below_thresholds_is_silent():
    events = [_event(1, "failed", "tools"), _event(2, "failed", "tools")]
    core = PredictiveCore(task_lifecycle=StubLifecycle(events),
                          error_log=StubErrorLog("سجل الأخطاء فارغ."))
    assert core.scan() == []
    assert core.status() == {"signals": 0, "keys": []}


def test_scan_survives_broken_backends():
    class Broken:
        def events(self, task_id=None, limit=100):
            raise RuntimeError("db gone")

    class BrokenLog:
        def tail(self, limit=20):
            raise RuntimeError("log gone")

    core = PredictiveCore(task_lifecycle=Broken(), error_log=BrokenLog())
    assert core.scan() == []


def test_raise_reminders_dedups_within_cooldown(tmp_path):
    now = datetime.now(timezone.utc)
    engine = StubEngine()
    core = PredictiveCore(state_path=tmp_path / "state" / "predictive.json")
    findings = [{"key": "task-fails:tools", "suggestion": "راجع مهام الأدوات."}]
    created = core.raise_reminders(findings, engine, now=now)
    assert created == ["task-fails:tools"]
    assert len(engine.calls) == 1
    again = core.raise_reminders(findings, engine, now=now + timedelta(hours=2))
    assert again == []
    assert len(engine.calls) == 1
    later = core.raise_reminders(findings, engine, now=now + timedelta(hours=25))
    assert later == ["task-fails:tools"]
    assert len(engine.calls) == 2


def test_raise_reminders_survives_engine_failure(tmp_path):
    class FailingEngine:
        def add_reminder(self, *args, **kwargs):
            raise ValueError("موعد التذكير يجب أن يكون في المستقبل.")

    core = PredictiveCore(state_path=tmp_path / "predictive.json")
    findings = [{"key": "errors:veio.sandbox", "suggestion": "افحص السجل."}]
    created = core.raise_reminders(
        findings, FailingEngine(),
        now=datetime.now(timezone.utc) - timedelta(days=30),
    )
    assert created == []
    assert core.status()["signals"] == 0


def test_scan_ignores_bad_event_shapes():
    events = [{"task_id": "not-int", "state": "garbage"}, _event(1, "failed", "tools")]
    core = PredictiveCore(task_lifecycle=StubLifecycle(events))
    findings = core.scan()
    assert all(f["key"] == "task-fails:tools" for f in findings)


@pytest.mark.parametrize("phase,expected", [("completed", 0), ("failed", 1)])
def test_scan_counts_terminal_phases_only_from_state(phase, expected):
    events = [_event(1, phase, "computer") for _ in range(3)]
    core = PredictiveCore(task_lifecycle=StubLifecycle(events))
    assert len(core.scan()) == expected
