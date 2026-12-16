"""اختبارات سجل أحداث المهام واستمرار الحالة بعد التعطل — نظام #3."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

import sys
ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from veio_background_jobs import AgentJobRegistry, JobEventJournal, TERMINAL_STATES


def _wait_terminal(journal: JobEventJournal, job_id: str, timeout: float = 5.0) -> dict:
    deadline = time.monotonic() + timeout
    last: dict = {}
    while time.monotonic() < deadline:
        last = journal.rebuild_state(job_id).get(job_id, {})
        if last.get("status") in TERMINAL_STATES:
            return last
        time.sleep(0.02)
    return last


def test_journal_append_rebuild_and_corruption_tolerance(tmp_path):
    path = tmp_path / "events.jsonl"
    journal = JobEventJournal(path)
    journal.append({"job_id": "pytest-aaaaaaaaaaaaaaaa", "status": "queued", "ts": "2026-01-01T00:00:00Z"})
    with path.open("a", encoding="utf-8") as fh:
        fh.write("{سطر تالف")
    journal.append({"job_id": "pytest-aaaaaaaaaaaaaaaa", "status": "completed", "ts": "2026-01-01T00:00:05Z"})
    journal.append({"job_id": "pytest-bbbbbbbbbbbbbbbb", "status": "failed", "ts": "2026-01-01T00:00:06Z"})
    state = journal.rebuild_state()
    assert state["pytest-aaaaaaaaaaaaaaaa"]["status"] == "completed"
    assert state["pytest-bbbbbbbbbbbbbbbb"]["status"] == "failed"
    one = journal.rebuild_state("pytest-aaaaaaaaaaaaaaaa")
    assert set(one) == {"pytest-aaaaaaaaaaaaaaaa"}


def test_journal_rotation_keeps_newest_half(tmp_path):
    path = tmp_path / "events.jsonl"
    journal = JobEventJournal(path, max_bytes=64_000)
    filler = "x" * 900
    for index in range(90):
        journal.append({"job_id": f"pytest-{index:016d}", "status": "queued", "ts": f"2026-01-01T00:00:{index:02d}Z",
                        "filler": filler})
    events = journal.read_events()
    assert 0 < len(events) < 90
    assert max(int(e["job_id"].split("-")[1]) for e in events) >= 45


def test_registry_writes_journal_events_and_completion(tmp_path):
    journal = JobEventJournal(tmp_path / "events.jsonl")
    registry = AgentJobRegistry(max_workers=2, journal=journal)
    job_id = registry.start("pytest", "مهمة قصيرة", "owner-1", lambda handle, ev: "تم")
    final = _wait_terminal(journal, job_id)
    assert final.get("status") == "completed"
    kinds = [e.get("status") for e in journal.read_events(job_id)]
    assert "queued" in kinds and "completed" in kinds
    registry.close(wait=True)


def test_registry_close_marks_running_jobs_interrupted_in_journal(tmp_path):
    journal = JobEventJournal(tmp_path / "events.jsonl")
    registry = AgentJobRegistry(max_workers=1, journal=journal)
    started = __import__("threading").Event()

    def runner(handle, cancel_event):
        started.set()
        cancel_event.wait(5.0)
        return "لم يكتمل"

    job_id = registry.start("pytest", "مهمة طويلة", "owner-1", runner)
    assert started.wait(5.0)
    registry.close(wait=False, cancel_futures=True)
    deadline = time.monotonic() + 5.0
    last = {}
    while time.monotonic() < deadline:
        last = journal.rebuild_state(job_id).get(job_id, {})
        if last.get("status") in TERMINAL_STATES or last.get("status") == "interrupted":
            break
        time.sleep(0.02)
    assert last.get("status") in ("interrupted", "killed", "failed")
    interrupted_events = [e for e in journal.read_events(job_id) if e.get("event") == "interrupted"]
    assert interrupted_events, "يجب تسجيل حدث interrupted في سجل الأحداث"
    report = registry.recovery_report()
    assert report["journal_jobs"] >= 1


def test_recovery_report_without_journal(tmp_path):
    registry = AgentJobRegistry(max_workers=1)
    report = registry.recovery_report()
    assert report == {"journal": None, "jobs": {}}
    registry.close(wait=True)
