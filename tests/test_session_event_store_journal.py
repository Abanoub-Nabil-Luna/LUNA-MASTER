# -*- coding: utf-8 -*-
"""أحداث دفتر الجلسات الحية (turns/أدوات/fork) — المرحلة 2 من خطة إغلاق القدرات.

يثبت أن: الأحداث الحية تُسجَّل في الدفتر دون تغيير الإسقاط المتوافق مع JSON،
والتحقق فاشل مغلق (نوع/حقل/جلسة غير صالحة ترفع)، والسلسلة الهاشية والاستعادة
يظلان سليمين مع الخلط بين sync() والأحداث الحية، وأن record_chat_event في
chat_runtime معزول تمامًا (لا يرفع أبدًا ويعيد False بلا دفتر).
"""
from __future__ import annotations

import importlib
import multiprocessing

import pytest

from veio_session_event_store import SessionEventStore, SessionEventStoreError


def _seeded_store(tmp_path):
    store = SessionEventStore(tmp_path / "chat_events.sqlite3")
    state = {
        "active_id": "session-1",
        "sessions": [
            {"id": "session-1", "title": "جلسة", "created_at": "2026-12-13T10:00:00",
             "updated_at": "2026-12-13T10:00:00", "messages": []},
        ],
    }
    store.sync(state)
    return store, state


def test_turn_events_record_without_changing_projection(tmp_path):
    store, state = _seeded_store(tmp_path)
    before = store.snapshot()

    first = store.record("turn_started", "session-1", {"turn_id": "t1"})
    assert first["seq"] == store.integrity_report()["events"]
    assert store.record("turn_completed", "session-1", {"turn_id": "t1"})
    assert store.snapshot() == before
    kinds = [event["event"] for event in store.events(session_id="session-1")]
    assert kinds[-2:] == ["turn_started", "turn_completed"]
    assert store.integrity_report()["ok"] is True
    store.close()


def test_turn_events_reject_unknown_session_and_bad_payloads(tmp_path):
    store, _state = _seeded_store(tmp_path)

    with pytest.raises(SessionEventStoreError):
        store.record("turn_started", "missing", {"turn_id": "t1"})
    with pytest.raises(SessionEventStoreError):
        store.record("turn_failed", "session-1", {"turn_id": "t1"})
    with pytest.raises(SessionEventStoreError):
        store.record("turn_failed", "session-1", {"turn_id": "", "error": "boom"})
    with pytest.raises(SessionEventStoreError):
        store.record("tool_call_failed", "session-1", {"tool": "web_search"})
    with pytest.raises(SessionEventStoreError):
        store.record("unknown_event", "session-1", {})
    assert store.integrity_report()["journal_records"] == 0
    store.close()


def test_tool_events_and_fork_are_journal_only(tmp_path):
    store, _state = _seeded_store(tmp_path)
    before = store.snapshot()

    store.record("tool_call_started", "session-1", {"tool": "web_search"})
    store.record("tool_call_completed", "session-1", {"tool": "web_search"})
    store.record("tool_call_failed", "session-1", {"tool": "mcp_call", "error_type": "TimeoutError"})
    store.record("session_forked", "session-1",
                 {"fork_id": "fork-1", "up_to_message_index": 0, "title": "تفريعة"})

    assert store.snapshot() == before
    report = store.integrity_report()
    assert report["ok"] is True and report["journal_records"] == 4
    kinds = [event["event"] for event in store.events(session_id="session-1")]
    assert "session_forked" in kinds
    store.close()


def test_journal_events_survive_restore_with_hash_chain(tmp_path):
    store, state = _seeded_store(tmp_path)
    store.record("turn_started", "session-1", {"turn_id": "t1"})
    store.record("turn_failed", "session-1", {"turn_id": "t1", "error": "boom"})
    store.close()

    restored = SessionEventStore(store.path)
    assert restored.integrity_report()["ok"] is True
    assert restored.integrity_report()["journal_records"] == 2
    kinds = [event["event"] for event in restored.events(session_id="session-1")]
    assert kinds[-2:] == ["turn_started", "turn_failed"]
    restored.close()


def test_sync_stays_correct_after_journal_events(tmp_path):
    store, state = _seeded_store(tmp_path)
    store.record("turn_started", "session-1", {"turn_id": "t1"})

    state["sessions"][0]["messages"].append({"sender": "أنت", "message": "سؤال"})
    count = store.sync(state)
    assert count == 1  # رسالة واحدة ملحقة فقط — أحداث الـturn ما بتبقّصش من الفرق
    assert store.snapshot() == state
    kinds = [event["event"] for event in store.events(session_id="session-1")]
    assert kinds[-2:] == ["turn_started", "message_appended"]
    assert store.integrity_report()["ok"] is True
    store.close()


def test_tool_agent_forwards_registry_events_to_listener():
    from loky_agent_loop import Tool, ToolAgent

    calls = {"n": 0}

    def llm(messages, **_kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return '{"tool": "add_numbers", "args": {"a": 2, "b": 3}, "thought": "نحسب"}'
        return '{"final": "الناتج 5."}'

    tool = Tool(
        name="add_numbers",
        description="Add two numbers and return the sum.",
        params={"a": "first number", "b": "second number"},
        fn=lambda args: str(float(args["a"]) + float(args["b"])),
        risk="read",
    )
    events = []
    agent = ToolAgent(llm, [tool], confirm=lambda _d: True, level="auto", verify="never",
                      tool_event_listener=events.append)
    result = agent.run("احسب مجموع 2 و 3")
    assert result.tools_used == ["add_numbers"]
    assert [event["event"] for event in events] == ["tool.call_started", "tool.call_completed"]
    assert [event["tool"] for event in events] == ["add_numbers", "add_numbers"]

    silent = ToolAgent(llm, [tool], confirm=lambda _d: True, level="auto", verify="never")
    assert silent._tool_events_dispose is None


def test_record_chat_event_is_fully_isolated(tmp_path):
    chat_runtime = importlib.import_module("modules.services.chat_runtime")
    original = chat_runtime.CHAT_EVENT_STORE
    try:
        chat_runtime.CHAT_EVENT_STORE = None
        assert chat_runtime.record_chat_event("turn_started", "s1", turn_id="t1") is False
        assert chat_runtime.chat_journal_report() is None

        store = SessionEventStore(tmp_path / "chat_events.sqlite3")
        store.sync({"active_id": "s1", "sessions": [
            {"id": "s1", "title": "t", "created_at": "x", "updated_at": "x", "messages": []}]})
        chat_runtime.CHAT_EVENT_STORE = store
        assert chat_runtime.record_chat_event("turn_completed", "s1", turn_id="t1") is True
        # فشل التحقق لا يُرفع أبدًا: جلسة غير موجودة → False فقط.
        assert chat_runtime.record_chat_event("turn_started", "missing", turn_id="t1") is False
        assert chat_runtime.chat_journal_report()["journal_records"] == 1
        store.close()
    finally:
        chat_runtime.CHAT_EVENT_STORE = original


def _append_turn_event_in_process(path_text, turn_id, barrier):
    store = SessionEventStore(path_text)
    barrier.wait(timeout=20)
    store.record("turn_started", "session-1", {"turn_id": turn_id})
    store.close()


def test_two_processes_append_without_losing_hash_chain_events(tmp_path):
    path = tmp_path / "chat_events.sqlite3"
    seed = SessionEventStore(path)
    seed.sync({
        "active_id": "session-1",
        "sessions": [{
            "id": "session-1", "title": "Concurrent",
            "created_at": "x", "updated_at": "x", "messages": [],
        }],
    })
    seed.close()

    context = multiprocessing.get_context("spawn")
    barrier = context.Barrier(2)
    processes = [
        context.Process(
            target=_append_turn_event_in_process,
            args=(str(path), f"turn-{index}", barrier),
        )
        for index in range(2)
    ]
    for process in processes:
        process.start()
    for process in processes:
        process.join(timeout=35)
    for process in processes:
        if process.is_alive():
            process.terminate()
            process.join(timeout=5)
            pytest.fail("Session event writer process did not finish.")
        assert process.exitcode == 0

    restored = SessionEventStore(path)
    report = restored.integrity_report()
    assert report["ok"] is True
    # seed.sync ينتج session_created + active_session_changed (عقد
    # test_veio_session_event_store)، وكل عملية تابعة تسجل turn_started واحدًا.
    assert report["events"] == 4
    turn_ids = {
        event["payload"]["turn_id"]
        for event in restored.events(session_id="session-1")
        if event["event"] == "turn_started"
    }
    assert turn_ids == {"turn-0", "turn-1"}
    restored.close()
