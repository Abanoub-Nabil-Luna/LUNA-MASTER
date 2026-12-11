import sqlite3

import pytest

from agent_task_lifecycle import AgentTaskLifecycle


def test_restore_marks_interrupted_tasks_and_recovers_event_history(tmp_path):
    path = tmp_path / "agent_tasks.sqlite3"
    first = AgentTaskLifecycle(store_path=path)
    task_id = first.begin("tools")
    assert first.record_progress(task_id)
    assert first.request_approval(task_id)
    assert first.answer_approval(task_id, True)
    first.close()

    restored = AgentTaskLifecycle(store_path=path)
    status = restored.panel_status()
    assert status["active_count"] == 0
    assert "انقطاع التطبيق" in status["value"]
    assert restored.integrity_report()["ok"] is True
    assert [item["event"] for item in restored.events(task_id)] == [
        "task.started", "task.progress", "task.approval_requested",
        "task.approval_answered", "task.interrupted",
    ]
    restored.close()


def test_terminal_tasks_are_not_marked_interrupted(tmp_path):
    path = tmp_path / "agent_tasks.sqlite3"
    first = AgentTaskLifecycle(store_path=path)
    task_id = first.begin("computer")
    assert first.complete(task_id, verified=True)
    first.close()

    restored = AgentTaskLifecycle(store_path=path)
    assert restored.panel_status()["value"] == "المهمة اكتملت"
    assert restored.panel_status()["active_count"] == 0
    assert restored.integrity_report()["ok"] is True
    restored.close()


def test_journal_rejects_updates_and_deletes(tmp_path):
    path = tmp_path / "agent_tasks.sqlite3"
    lifecycle = AgentTaskLifecycle(store_path=path)
    lifecycle.begin("tools")
    lifecycle.close()
    connection = sqlite3.connect(path)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("DELETE FROM agent_task_events")
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("UPDATE agent_task_events SET event_type='tampered'")
    connection.close()


def test_journal_does_not_store_prompts_or_exception_messages(tmp_path):
    path = tmp_path / "agent_tasks.sqlite3"
    lifecycle = AgentTaskLifecycle(store_path=path)
    task_id = lifecycle.begin("tools")
    assert lifecycle.fail(task_id, "PermissionError: private user content")
    records = repr(lifecycle.events(task_id))
    assert "private user content" not in records
    assert "prompt" not in records.lower()
    assert lifecycle.integrity_report()["ok"] is True
    lifecycle.close()


def test_corrupted_hash_chain_is_detected_and_not_restored(tmp_path):
    path = tmp_path / "agent_tasks.sqlite3"
    lifecycle = AgentTaskLifecycle(store_path=path)
    task_id = lifecycle.begin("tools")
    lifecycle.record_progress(task_id)
    lifecycle.close()

    connection = sqlite3.connect(path)
    connection.execute("DROP TRIGGER agent_task_events_no_update")
    connection.execute("UPDATE agent_task_events SET payload_json='{}' WHERE seq=1")
    connection.commit()
    connection.close()

    restored = AgentTaskLifecycle(store_path=path)
    report = restored.integrity_report()
    assert report["ok"] is False
    assert report["events"] == 0
    restored.close()
