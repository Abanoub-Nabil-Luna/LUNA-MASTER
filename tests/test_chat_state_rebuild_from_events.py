# -*- coding: utf-8 -*-
"""معيار خروج المرحلة 2: حذف chat_history.json وإعادة التهيئة يعيد بناء الحالة من الأحداث.

يثبت أن initialize() يسقط إلى snapshot() من دفتر الأحداث عندما يكون
chat_history.json مفقودًا أو تالفًا، وأن persist_chats() بعدها يعيد
كتابة JSON مشتقًا من الإسقاط — بلا فقد جلسات ولا رسائل.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for entry in (ROOT, ROOT / "modules" / "services", ROOT / "modules" / "core"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from veio_session_event_store import SessionEventStore  # noqa: E402


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    import chat_runtime

    monkeypatch.setattr(chat_runtime, "CHAT_DATA", {}, raising=False)
    monkeypatch.setattr(chat_runtime, "CHAT_EVENT_STORE", None, raising=False)

    history_path = tmp_path / "chat_history.json"
    store_path = tmp_path / "lok_data" / "chat_sessions.sqlite3"

    def load_json(path, default=None):
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return default

    def save_json(path, data):
        Path(path).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    chat_runtime.bind(
        BASE_DIR=tmp_path,
        CHAT_HISTORY_PATH=history_path,
        SessionEventStore=SessionEventStore,
        build_system_prompt=lambda: "system",
        load_json=load_json,
        save_json=save_json,
        UI=type("UIStub", (), {})(),
        PARTIAL_FEATURES=type("PartialStub", (), {"state": {}})(),
    )
    yield chat_runtime, history_path, store_path, load_json, save_json
    store = chat_runtime.CHAT_EVENT_STORE
    if store is not None:
        store.close()


def _seed_journal(store_path, history_path):
    store = SessionEventStore(store_path)
    state = {
        "active_id": "session-1",
        "sessions": [
            {"id": "session-1", "title": "جلسة موثقة", "created_at": "2026-12-13T10:00:00",
             "updated_at": "2026-12-13T10:00:00",
             "messages": [{"role": "user", "content": "مرحبًا"}]},
            {"id": "session-2", "title": "جلسة ثانية", "created_at": "2026-12-13T11:00:00",
             "updated_at": "2026-12-13T11:00:00",
             "messages": [{"role": "assistant", "content": "أهلًا"}]},
        ],
    }
    store.sync(state)
    history_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    store.close()


def test_deleted_history_is_rebuilt_from_events(runtime, tmp_path):
    chat_runtime, history_path, store_path, load_json, _ = runtime
    _seed_journal(store_path, history_path)
    history_path.unlink()

    chat_runtime.initialize()

    rebuilt = chat_runtime.chat_data()
    ids = {s["id"] for s in rebuilt["sessions"]}
    assert {"session-1", "session-2"} <= ids, "الجلسات يجب أن تُستعاد من الأحداث"
    session1 = next(s for s in rebuilt["sessions"] if s["id"] == "session-1")
    assert session1["messages"] == [{"role": "user", "content": "مرحبًا"}]


def test_corrupt_history_is_rebuilt_from_events(runtime, tmp_path):
    chat_runtime, history_path, store_path, _, _ = runtime
    _seed_journal(store_path, history_path)
    history_path.write_text("{broken json", encoding="utf-8")

    chat_runtime.initialize()

    rebuilt = chat_runtime.chat_data()
    assert any(s["id"] == "session-1" for s in rebuilt["sessions"])


def test_persist_after_rebuild_writes_json_derived_from_projection(runtime, tmp_path):
    chat_runtime, history_path, store_path, load_json, _ = runtime
    _seed_journal(store_path, history_path)
    history_path.unlink()

    chat_runtime.initialize()
    chat_runtime.persist_chats()

    derived = load_json(history_path)
    assert isinstance(derived, dict) and isinstance(derived.get("sessions"), list)
    ids = {s["id"] for s in derived["sessions"]}
    assert {"session-1", "session-2"} <= ids
    assert derived["sessions"][0]["messages"] == [{"role": "user", "content": "مرحبًا"}]


def test_fork_active_session_copies_messages_and_records_journal_event(runtime, tmp_path):
    chat_runtime, history_path, store_path, load_json, _ = runtime
    _seed_journal(store_path, history_path)
    chat_runtime.initialize()

    chat_runtime.chat_data()["active_id"] = "session-1"
    fork = chat_runtime.fork_active_session()

    assert fork["id"] != "session-1"
    assert fork["title"].endswith("(فرع)")
    assert fork["messages"] == [{"role": "user", "content": "مرحبًا"}]
    assert chat_runtime.chat_data()["active_id"] == fork["id"]

    store = SessionEventStore(store_path)
    try:
        fork_events = [e for e in store.events(session_id=fork["id"], limit=50)
                       if e["event"] == "session_forked"]
        assert len(fork_events) == 1
        assert fork_events[0]["payload"]["fork_id"] == fork["id"]
    finally:
        store.close()
