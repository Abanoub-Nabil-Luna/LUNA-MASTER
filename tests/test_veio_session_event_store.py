import sqlite3

import pytest

from veio_session_event_store import SessionEventStore, SessionEventStoreError


def _state():
    return {
        "active_id": "session-1",
        "sessions": [
            {
                "id": "session-1",
                "title": "محادثة أولى",
                "created_at": "2026-12-11T10:00:00",
                "updated_at": "2026-12-11T10:00:00",
                "messages": [
                    {"sender": "أنت", "message": "ابدأ"},
                    {"sender": "LOKY", "message": "تمام"},
                ],
            }
        ],
    }


def test_initial_snapshot_is_imported_as_events_and_replays(tmp_path):
    path = tmp_path / "chat_events.sqlite3"
    store = SessionEventStore(path)
    state = _state()

    count = store.sync(state)
    assert count == 4  # create, two message appends, active session
    assert store.snapshot() == state
    assert store.integrity_report()["ok"] is True
    assert [event["event"] for event in store.events("session-1")] == [
        "session_created", "message_appended", "message_appended",
        "active_session_changed",
    ]
    store.close()

    restored = SessionEventStore(path)
    assert restored.snapshot() == state
    assert restored.integrity_report()["events"] == 4
    restored.close()


def test_incremental_message_append_is_idempotent(tmp_path):
    store = SessionEventStore(tmp_path / "chat_events.sqlite3")
    state = _state()
    store.sync(state)

    state["sessions"][0]["messages"].append(
        {"sender": "أنت", "message": "سؤال جديد"}
    )
    state["sessions"][0]["updated_at"] = "2026-12-11T10:01:00"
    count = store.sync(state)
    assert count == 2  # metadata update + one appended message
    assert store.sync(state) == 0
    assert store.snapshot() == state
    store.close()


def test_message_edit_uses_replacement_event_and_keeps_order(tmp_path):
    store = SessionEventStore(tmp_path / "chat_events.sqlite3")
    state = _state()
    store.sync(state)
    state["sessions"][0]["messages"][0]["message"] = "تم تعديل الرسالة"
    state["sessions"].append({
        "id": "session-2", "title": "الثانية", "messages": [],
    })
    state["sessions"] = [state["sessions"][1], state["sessions"][0]]
    state["active_id"] = "session-2"

    store.sync(state)
    assert store.snapshot() == state
    events = store.events("session-1")
    assert events[-1]["event"] == "messages_replaced"
    store.close()


def test_session_deletion_and_active_session_change_are_replayed(tmp_path):
    path = tmp_path / "chat_events.sqlite3"
    store = SessionEventStore(path)
    state = _state()
    state["sessions"].append({"id": "session-2", "title": "الثانية", "messages": []})
    store.sync(state)

    new_state = {
        "sessions": [state["sessions"][1]],
        "active_id": "session-2",
    }
    store.sync(new_state)
    assert store.snapshot() == new_state
    store.close()

    restored = SessionEventStore(path)
    assert restored.snapshot() == new_state
    restored.close()


def test_append_only_triggers_reject_update_and_delete(tmp_path):
    path = tmp_path / "chat_events.sqlite3"
    store = SessionEventStore(path)
    store.sync(_state())
    store.close()

    connection = sqlite3.connect(path)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("UPDATE chat_session_events SET event_type='tampered' WHERE seq=1")
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("DELETE FROM chat_session_events")
    connection.close()


def test_hash_chain_corruption_is_detected_and_reading_fails_closed(tmp_path):
    path = tmp_path / "chat_events.sqlite3"
    store = SessionEventStore(path)
    store.sync(_state())
    store.close()

    connection = sqlite3.connect(path)
    connection.execute("DROP TRIGGER chat_session_events_no_update")
    connection.execute("UPDATE chat_session_events SET payload_json='{}' WHERE seq=1")
    connection.commit()
    connection.close()

    corrupted = SessionEventStore(path)
    assert corrupted.integrity_report()["ok"] is False
    with pytest.raises(SessionEventStoreError):
        corrupted.snapshot()
    with pytest.raises(SessionEventStoreError):
        corrupted.sync(_state())
    corrupted.close()


def test_invalid_chat_snapshots_are_rejected_without_journal_mutation(tmp_path):
    store = SessionEventStore(tmp_path / "chat_events.sqlite3")
    with pytest.raises(SessionEventStoreError):
        store.sync({"sessions": [{"id": "x", "messages": ["not an object"]}]})
    with pytest.raises(SessionEventStoreError):
        store.sync({
            "sessions": [{"id": "x", "messages": []}, {"id": "x", "messages": []}],
        })
    assert store.integrity_report()["events"] == 0
    store.close()


def test_main_keeps_atomic_json_compatibility_snapshot_before_event_sync():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    persist_start = source.index("def persist_chats():")
    persist_end = source.index("# ============================================================", persist_start)
    body = source[persist_start:persist_end]
    json_save = body.index("save_json(CHAT_HISTORY_PATH, CHAT_DATA)")
    event_sync = body.index("CHAT_EVENT_STORE.sync(CHAT_DATA)")
    assert json_save < event_sync
    assert "SessionEventStore(BASE_DIR / 'lok_data' / 'chat_sessions.sqlite3')" in source
