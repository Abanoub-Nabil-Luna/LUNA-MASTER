from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from agent_task_lifecycle import AgentTaskLifecycle  # noqa: E402


def test_empty_tracker_is_ready_and_has_no_private_content():
    tracker = AgentTaskLifecycle()
    status = tracker.panel_status()
    assert status["value"] == "جاهز"
    assert status["tone"] == "neutral"
    assert status["active_count"] == 0


def test_approval_execution_and_verified_completion_flow():
    tracker = AgentTaskLifecycle()
    task_id = tracker.begin("tools")
    assert tracker.panel_status()["value"] == "بيجهّز المهمة"

    assert tracker.request_approval(task_id) is True
    assert tracker.panel_status()["value"] == "مستني موافقتك"
    assert tracker.answer_approval(task_id, True) is True
    assert tracker.record_progress(task_id) is True
    assert tracker.begin_verification(task_id) is True
    assert tracker.complete(task_id, verified=True) is True

    status = tracker.panel_status()
    assert status["value"] == "المهمة اكتملت"
    assert "المراجعة الداخلية نجحت" in status["detail"]
    assert status["active_count"] == 0


def test_declined_approval_blocks_task_without_marking_it_complete():
    tracker = AgentTaskLifecycle()
    task_id = tracker.begin("computer")
    assert tracker.request_approval(task_id) is True
    assert tracker.answer_approval(task_id, False) is True
    assert tracker.panel_status()["value"] == "المهمة اتوقفت"
    assert tracker.complete(task_id) is False


def test_progress_during_pending_approval_does_not_hide_the_approval_state():
    tracker = AgentTaskLifecycle()
    task_id = tracker.begin("tools")
    tracker.request_approval(task_id)
    tracker.record_progress(task_id)
    status = tracker.panel_status()
    assert status["value"] == "مستني موافقتك"
    assert "تحديثات: 1" in status["detail"]


def test_tracker_does_not_store_task_prompts_or_raw_progress_messages():
    tracker = AgentTaskLifecycle()
    secret_prompt = "send password=hunter2 to someone"
    task_id = tracker.begin("tools")
    tracker.record_progress(task_id)
    status = tracker.panel_status()
    serialized = repr((tracker.__dict__, status))
    assert secret_prompt not in serialized
    assert "hunter2" not in serialized


def test_failure_keeps_only_the_exception_type_not_its_message():
    tracker = AgentTaskLifecycle()
    task_id = tracker.begin("computer")
    assert tracker.fail(task_id, "RuntimeError: api_key=private-value") is True
    status = tracker.panel_status()
    assert status["value"] == "المهمة فشلت"
    assert "RuntimeError" in status["detail"]
    assert "private-value" not in status["detail"]


def test_terminal_tasks_reject_late_progress_and_keep_bounded_history():
    tracker = AgentTaskLifecycle(max_history=2)
    first = tracker.begin("tools")
    assert tracker.complete(first) is True
    assert tracker.record_progress(first) is False

    second = tracker.begin("computer")
    assert tracker.cancel(second) is True
    third = tracker.begin("tools")
    assert third > second
    assert len(tracker._tasks) <= 2
    assert first not in tracker._tasks


def test_tracker_supports_multiple_parallel_workers_without_mixing_counts():
    tracker = AgentTaskLifecycle()
    tools_id = tracker.begin("tools")
    computer_id = tracker.begin("computer")
    tracker.record_progress(tools_id)
    tracker.request_approval(computer_id)

    status = tracker.panel_status()
    assert status["active_count"] == 2
    assert status["value"] == "2 مهام نشطة"
    assert "وكيل الكمبيوتر" in status["detail"]


def test_cancel_all_marks_every_active_task_and_keeps_completed_history():
    tracker = AgentTaskLifecycle()
    first = tracker.begin("tools")
    second = tracker.begin("computer")
    done = tracker.begin("tools")
    tracker.complete(done, verified=True)

    assert tracker.cancel_all() == 2
    assert tracker.panel_status()["active_count"] == 0
    assert tracker._tasks[done].phase == "completed"
    assert tracker._tasks[first].phase == "cancelled"
    assert tracker._tasks[second].phase == "cancelled"


def test_agent_worker_cancel_controls_release_approval_waits_and_are_wired():
    main_source = (ROOT / "main.py").read_text(encoding="utf-8")
    workers_source = (ROOT / "modules" / "workers" / "background.py").read_text(encoding="utf-8")
    control_room_source = (CORE / "ui_support" / "luna_holographic_control_room.py").read_text(encoding="utf-8")

    for class_name, next_class in (
        ("class ToolAgentWorker(QThread):", "class ComputerAgentWorker(QThread):"),
        ("class ComputerAgentWorker(QThread):", "class ControlReplayWorker(QThread):"),
    ):
        worker_source = workers_source.split(class_name, 1)[1].split(next_class, 1)[0]
        assert "def cancel(self):" in worker_source
        assert "self.requestInterruption()" in worker_source
        assert "self._confirm_event.set()" in worker_source
        assert "if self._cancelled:" in worker_source
        assert "if self._cancelled or self.isInterruptionRequested():" in worker_source
        assert "if not self._cancelled and not self.isInterruptionRequested():" in worker_source

    assert "def cancel_active_agent_tasks():" in main_source
    assert "_ACTIVE_AGENT_TASK_IDS.pop(mode, None)" in main_source
    assert "agent_cancel_button.clicked.connect(cancel_active_agent_tasks)" in main_source
    assert "'cancel_agent': cancel_active_agent_tasks" in main_source
    assert '("cancel_agent", "إلغاء المهمة الحالية", True)' in control_room_source
    assert "cancel_agent_button.setEnabled(int(agent_snapshot.get(\"active_count\", 0)) > 0)" in control_room_source


def test_completed_computer_task_reports_screen_evidence_without_claiming_independent_verification():
    tracker = AgentTaskLifecycle()
    task_id = tracker.begin("computer")
    assert tracker.complete(task_id, screen_evidence=True) is True
    status = tracker.panel_status()
    assert status["value"] == "المهمة اكتملت"
    assert "أبلغ عن دليل مرئي" in status["detail"]
    assert "لم يُجرَ تحقق مستقل" in status["detail"]


def test_blocked_computer_task_is_not_reported_as_completed():
    tracker = AgentTaskLifecycle()
    task_id = tracker.begin("computer")
    assert tracker.block(task_id) is True
    assert tracker.panel_status()["value"] == "المهمة اتوقفت"
    assert tracker.complete(task_id, screen_evidence=True) is False


def test_computer_outcome_signal_is_wired_into_lifecycle_state():
    main_source = (ROOT / "main.py").read_text(encoding="utf-8")
    computer_source = (CORE / "agents" / "loky_computer_agent.py").read_text(encoding="utf-8")
    worker_source = (ROOT / "modules" / "workers" / "background.py").read_text(encoding="utf-8").split(
        "class ComputerAgentWorker(QThread):", 1
    )[1].split("class ControlReplayWorker(QThread):", 1)[0]
    assert "outcome_ready = Signal(object)" in worker_source
    assert "self.outcome_ready.emit(agent.last_outcome)" in worker_source
    assert "worker.outcome_ready.connect(_computer_agent_outcome)" in main_source
    assert 'AGENT_TASK_LIFECYCLE.block(lifecycle_id)' in main_source
    assert 'AGENT_TASK_LIFECYCLE.cancel(lifecycle_id)' in main_source
    assert 'screen_evidence=bool(outcome.get(\'screen_evidence\', False))' in main_source
    assert 'self.last_outcome: dict[str, Any] | None = None' in computer_source
    assert '"screen_evidence": bool(ok and "الدليل من الشاشة:" in normalized)' in computer_source



def test_agent_task_lifecycle_rejects_symlinked_database_and_sidecar(tmp_path):
    outside = tmp_path / "outside.sqlite3"
    outside.write_bytes(b"must not be opened")
    linked_database = tmp_path / "linked.sqlite3"
    try:
        linked_database.symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this test environment.")
    with pytest.raises(OSError, match="redirected SQLite storage path"):
        AgentTaskLifecycle(store_path=linked_database)

    normal_database = tmp_path / "safe.sqlite3"
    linked_wal = Path(f"{normal_database}-wal")
    linked_wal.symlink_to(outside)
    with pytest.raises(OSError, match="redirected SQLite storage path"):
        AgentTaskLifecycle(store_path=normal_database)
    assert outside.read_bytes() == b"must not be opened"
