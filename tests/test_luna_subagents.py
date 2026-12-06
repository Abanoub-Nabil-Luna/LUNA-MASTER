from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_subagents import LunaSubagentManager, SubagentTaskError  # noqa: E402


class FakeOrchestrator:
    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.calls = []

    def run_agent(self, role, task, context):
        self.calls.append((role, task, context))
        if self.responses:
            response = self.responses.pop(0)
            if isinstance(response, Exception):
                raise response
            return response
        return "تم تنفيذ المهمة بنجاح."


def test_explicit_subagent_task_lifecycle_persists_and_redacts_sensitive_text(tmp_path):
    store = tmp_path / "state" / "tasks.json"
    orchestrator = FakeOrchestrator([
        "النتيجة: api_key=MODEL_SECRET_123 وAuthorization: Bearer TOKEN_SECRET_456"
    ])
    manager = LunaSubagentManager(store, orchestrator=orchestrator)

    created = manager.create(
        "researcher",
        "ابحث عن الميزة api_key=INPUT_SECRET_123",
        "Authorization: Bearer CONTEXT_SECRET_456",
    )
    assert created["status"] == "queued"
    assert created["attempts"] == 0
    task_id = created["id"]

    completed = manager.run(task_id)
    assert completed["status"] == "completed"
    assert completed["attempts"] == 1
    assert completed["result"]
    assert "INPUT_SECRET_123" not in completed["task"]
    assert "CONTEXT_SECRET_456" not in completed["context"]
    assert "MODEL_SECRET_123" not in completed["result"]
    assert "TOKEN_SECRET_456" not in completed["result"]

    persisted = json.loads(store.read_text(encoding="utf-8"))
    serialized = json.dumps(persisted, ensure_ascii=False)
    for secret in (
        "INPUT_SECRET_123",
        "CONTEXT_SECRET_456",
        "MODEL_SECRET_123",
        "TOKEN_SECRET_456",
    ):
        assert secret not in serialized
    assert manager.get(task_id)["status"] == "completed"
    assert len(orchestrator.calls) == 1


def test_running_task_becomes_interrupted_after_restart_and_is_not_auto_resumed(tmp_path):
    store = tmp_path / "tasks.json"
    first = LunaSubagentManager(store, orchestrator=FakeOrchestrator())
    task = first.create("coder", "راجع الملف")
    payload = json.loads(store.read_text(encoding="utf-8"))
    payload["tasks"][0]["status"] = "running"
    payload["tasks"][0]["attempts"] = 1
    store.write_text(json.dumps(payload), encoding="utf-8")

    second_orchestrator = FakeOrchestrator(["اكتملت المراجعة بعد استئناف يدوي."])
    second = LunaSubagentManager(store, orchestrator=second_orchestrator)

    recovered = second.get(task["id"])
    assert recovered["status"] == "interrupted"
    assert recovered["attempts"] == 1
    assert second_orchestrator.calls == []

    resumed = second.run(task["id"])
    assert resumed["status"] == "completed"
    assert resumed["attempts"] == 2
    assert len(second_orchestrator.calls) == 1


def test_failed_task_keeps_only_exception_type_and_can_be_explicitly_retried(tmp_path):
    orchestrator = FakeOrchestrator([
        RuntimeError("private request content SHOULD_NOT_BE_STORED"),
        "نجحت المحاولة الثانية.",
    ])
    manager = LunaSubagentManager(tmp_path / "tasks.json", orchestrator=orchestrator)
    task = manager.create("debugger", "شخّص الخطأ")

    failed = manager.run(task["id"])
    assert failed["status"] == "failed"
    assert failed["error"] == "RuntimeError"
    assert "SHOULD_NOT_BE_STORED" not in json.dumps(failed, ensure_ascii=False)

    completed = manager.run(task["id"])
    assert completed["status"] == "completed"
    assert completed["attempts"] == 2
    assert completed["result"] == "نجحت المحاولة الثانية."

    limited = LunaSubagentManager(
        tmp_path / "limited.json",
        orchestrator=FakeOrchestrator([RuntimeError("failure")]),
        max_attempts=1,
    )
    one_try = limited.create("researcher", "مهمة محدودة")
    assert limited.run(one_try["id"])["status"] == "failed"
    with pytest.raises(SubagentTaskError, match="الحد الأقصى"):
        limited.run(one_try["id"])


def test_cancel_only_cancels_queued_tasks_not_an_active_model_request(tmp_path):
    manager = LunaSubagentManager(tmp_path / "tasks.json")
    queued = manager.create("writer", "مهمة لا تبدأ")
    cancelled = manager.cancel(queued["id"])
    assert cancelled["cancelled"] is True
    assert manager.get(queued["id"])["status"] == "cancelled"

    class CancellingOrchestrator:
        def __init__(self):
            self.cancel_result = None

        def run_agent(self, role, task, context):
            self.cancel_result = manager.cancel(active["id"])
            return "الطلب الجاري اكتمل."

    orchestrator = CancellingOrchestrator()
    manager.bind_orchestrator(orchestrator)
    active = manager.create("researcher", "طلب جارٍ")
    result = manager.run(active["id"])

    assert orchestrator.cancel_result["cancelled"] is False
    assert orchestrator.cancel_result["status"] == "running"
    assert result["status"] == "completed"


def test_invalid_roles_empty_tasks_and_oversized_inputs_are_rejected(tmp_path):
    manager = LunaSubagentManager(tmp_path / "tasks.json", orchestrator=FakeOrchestrator())
    with pytest.raises(SubagentTaskError, match="الدور"):
        manager.create("unknown_role", "مهمة")
    with pytest.raises(SubagentTaskError, match="مهمة"):
        manager.create("researcher", "   ")
    with pytest.raises(SubagentTaskError, match="أطول"):
        manager.create("researcher", "x" * 8_001)
    with pytest.raises(SubagentTaskError, match="السياق"):
        manager.create("researcher", "مهمة", "x" * 5_001)


def test_invalid_task_identifier_is_rejected(tmp_path):
    manager = LunaSubagentManager(tmp_path / "tasks.json", orchestrator=FakeOrchestrator())
    with pytest.raises(SubagentTaskError, match="المهمة غير موجودة|معرّف"):
        manager.get("../outside")
