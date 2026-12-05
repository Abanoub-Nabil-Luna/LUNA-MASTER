# Phase 3: TaskOrchestrator extensions (cancel/priority/recovery/progress/autonomy),
# MemoryPlus (SemanticMemory.observe) and agent council wiring guards.
import json
from pathlib import Path

from loky_foundation import (
    AutonomyPolicy, EventBus, SecurityPolicy, TaskOrchestrator,
)


def _orch(tmp_path, level=None):
    policy = SecurityPolicy(tmp_path)
    orch = TaskOrchestrator(tmp_path, policy, EventBus(),
                            autonomy=AutonomyPolicy(level) if level else None)
    return orch, policy


def test_autonomy_policy_levels_and_validation():
    assert AutonomyPolicy().level == "approval_required"
    for level in ("read_only", "plan_only", "approval_required", "auto_low_risk"):
        AutonomyPolicy(level)
    try:
        AutonomyPolicy("unlimited")
        assert False, "unknown level must be rejected"
    except ValueError:
        pass
    assert AutonomyPolicy("read_only").execution_allowed[0] is False
    assert AutonomyPolicy("plan_only").execution_allowed[0] is False
    assert AutonomyPolicy("approval_required").execution_allowed[0] is True
    assert AutonomyPolicy("auto_low_risk").auto_run_allowed is True
    assert AutonomyPolicy("approval_required").auto_run_allowed is False


def test_execute_step_blocked_under_read_only_and_plan_only(tmp_path):
    for level in ("read_only", "plan_only"):
        orch, _ = _orch(tmp_path, level)
        orch.register_handler("safe_step", lambda params: "ok")
        task = orch.create_task("t", [{"id": "a", "title": "s", "action": "safe_step", "risk": "low"}])
        result = orch.execute_step(task["id"], "a")
        assert result["status"] == "blocked" and result["message"]
        assert task["id"] in [x["id"] for x in orch.list_tasks(10)]


def test_cancel_task_cancels_pending_steps_and_clears_tokens(tmp_path):
    orch, policy = _orch(tmp_path)
    orch.register_handler("safe_step", lambda params: "ok")
    task = orch.create_task("t", [
        {"id": "a", "title": "s", "action": "safe_step", "risk": "high"},
    ])
    waiting = orch.execute_step(task["id"], "a")
    assert waiting["status"] == "waiting_approval"
    assert orch.cancel_task(task["id"], reason="تغيير رأي المستخدم")
    stored = orch._find_task(task["id"])
    assert stored["status"] == "cancelled"
    assert stored["cancel_reason"] == "تغيير رأي المستخدم"
    assert stored["steps"][0]["status"] == "cancelled"
    assert "approval_token" not in stored["steps"][0]
    assert orch.cancel_task(task["id"]) is False  # already terminal
    assert orch.cancel_task("missing-id") is False


def test_cancel_task_emits_event(tmp_path):
    orch, _ = _orch(tmp_path)
    orch.register_handler("safe_step", lambda params: "ok")
    task = orch.create_task("t", [{"id": "a", "action": "safe_step", "risk": "low"}])
    seen = []
    orch.events.subscribe("task.cancelled", lambda e: seen.append(e["task_id"]))
    orch.cancel_task(task["id"])
    assert seen == [task["id"]]


def test_priority_and_queued_tasks_ordering(tmp_path):
    orch, _ = _orch(tmp_path)
    orch.register_handler("safe_step", lambda params: "ok")
    low = orch.create_task("منخفضة", [{"id": "a", "action": "safe_step", "risk": "low"}], priority=1)
    high = orch.create_task("عالية", [{"id": "a", "action": "safe_step", "risk": "low"}], priority=50)
    mid = orch.create_task("متوسطة", [{"id": "a", "action": "safe_step", "risk": "low"}])  # default 0
    queued = orch.queued_tasks()
    assert [x["id"] for x in queued] == [high["id"], low["id"], mid["id"]]
    orch.execute_step(high["id"], "a")
    assert [x["id"] for x in orch.queued_tasks()] == [low["id"], mid["id"]]
    stored = orch._find_task(low["id"])
    assert stored["priority"] == 1
    bad = orch.create_task("bad", [{"id": "a", "action": "safe_step", "risk": "low"}], priority="not-a-number")
    assert orch._find_task(bad["id"])["priority"] == 0
    clamped = orch.create_task("clamp", [{"id": "a", "action": "safe_step", "risk": "low"}], priority=9999)
    assert orch._find_task(clamped["id"])["priority"] == 100


def test_recover_stale_tasks_after_crash(tmp_path):
    orch, _ = _orch(tmp_path)
    orch.register_handler("safe_step", lambda params: "ok")
    task = orch.create_task("t", [{"id": "a", "action": "safe_step", "risk": "low"}])
    data = orch.store.read()
    data["tasks"][0]["status"] = "running"
    data["tasks"][0]["steps"][0]["status"] = "running"
    orch.store.write(data)
    recovered = orch.recover_stale_tasks()
    assert recovered == 1
    stored = orch._find_task(task["id"])
    assert stored["status"] == "pending"
    step = stored["steps"][0]
    assert step["status"] == "pending" and step["recovered"] is True
    assert orch.recover_stale_tasks() == 0
    assert orch.execute_step(task["id"], "a")["status"] == "completed"


def test_task_progress_reports_real_step_states(tmp_path):
    orch, _ = _orch(tmp_path)
    orch.register_handler("safe_step", lambda params: "ok")
    task = orch.create_task("تقدم", [
        {"id": "a", "action": "safe_step", "risk": "low"},
        {"id": "b", "action": "safe_step", "depends_on": ["a"], "risk": "low"},
        {"id": "c", "action": "safe_step", "depends_on": ["b"], "risk": "low"},
    ])
    progress = orch.task_progress(task["id"])
    assert progress["found"] and progress["total"] == 3
    assert progress["percent"] == 0.0 and progress["status"] == "pending"
    orch.execute_step(task["id"], "a")
    progress = orch.task_progress(task["id"])
    assert progress["completed"] == 1 and progress["percent"] == round(100 / 3, 1)
    assert progress["steps"]["pending"] == 2
    assert orch.task_progress("missing") == {"found": False}


def test_run_auto_steps_only_in_auto_low_risk_level(tmp_path):
    orch_default, _ = _orch(tmp_path)  # approval_required
    orch_default.register_handler("safe_step", lambda params: "ok")
    task = orch_default.create_task("t", [{"id": "a", "action": "safe_step", "risk": "low"}])
    result = orch_default.run_auto_steps(task["id"])
    assert result["executed"] == [] and result.get("blocked")

    orch_auto, _ = _orch(tmp_path, "auto_low_risk")
    orch_auto.register_handler("safe_step", lambda params: "ok")
    task2 = orch_auto.create_task("t2", [
        {"id": "a", "action": "safe_step", "risk": "low"},
        {"id": "b", "action": "safe_step", "depends_on": ["a"], "risk": "medium"},
    ])
    result = orch_auto.run_auto_steps(task2["id"])
    assert result["executed"] == ["a"]
    assert result["pending_approval"] == ["b"]  # medium stays behind the approval gate
    stored = orch_auto._find_task(task2["id"])
    assert stored["steps"][0]["status"] == "completed"
    assert stored["steps"][1]["status"] == "pending"


def test_medium_risk_still_requires_no_token_under_default_level(tmp_path):
    orch, policy = _orch(tmp_path)
    orch.register_handler("safe_step", lambda params: "ok")
    task = orch.create_task("t", [{"id": "a", "action": "safe_step", "risk": "medium"}])
    assert orch.execute_step(task["id"], "a")["status"] == "completed"


def test_semantic_memory_observe_captures_facts_and_explicit_only(tmp_path):
    from loky_memory_plus import SemanticMemory
    mem = SemanticMemory(tmp_path)
    assert mem.observe("اسمي أحمد وأنا مهندس برمجيات") is not None
    assert mem.observe("احفظ إن اجتماع الفريق كل يوم اتنين") is not None
    assert mem.observe("ازيك عامل ايه النهارده؟") is None  # ordinary chat is not stored
    assert mem.observe("ok") is None  # too short
    secret = mem.observe("الباسورد بتاعي password=secret123 وخلاص")
    assert secret is None or secret.get("action") == "rejected"
    assert not any("secret123" in it["text"] for it in mem.items)


def test_semantic_memory_context_block_and_search(tmp_path):
    from loky_memory_plus import SemanticMemory
    mem = SemanticMemory(tmp_path)
    mem.observe("اسمي أحمد")
    mem.observe("بشتغل مهندس برمجيات")
    block = mem.context_block("مين أحمد؟", limit=2)
    assert block and "أحمد" in block
    hits = mem.search("مهندس", limit=2)
    assert hits and any("برمجيات" in h["text"] for h in hits)


def test_main_wires_memory_plus_council_and_autonomy():
    src = Path("main.py").read_text(encoding="utf-8")
    assert "from loky_foundation import LOKYFoundation, AutonomyPolicy" in src
    assert "MEMORY_PLUS = SemanticMemory(BASE_DIR)" in src
    assert "MEMORY_PLUS.observe(message, source='chat')" in src
    assert "MEMORY_PLUS.context_block(message, limit=3)" in src
    assert "FOUNDATION.runtime.snapshot()" in src
    assert "AGENT_ORCHESTRATOR = _AgentOrchestrator(_thinking_llm, max_workers=_agent_parallel_workers)" in src
    assert "class CouncilWorker(QThread):" in src
    assert "AGENT_ORCHESTRATOR.council(self.task, self.context)" in src
    assert "FOUNDATION.orchestrator.autonomy = AutonomyPolicy(" in src
    assert "_complexity == 'complex' and COUNCIL_HINT_RE.search(message) and _launch_council(full_message)" in src


def test_council_formatter_and_council_flow():
    import sys
    sys.path.insert(0, str(Path("modules/core").resolve()))
    from loky_agents import AGENTS, Orchestrator
    calls = []

    def fake_llm(messages, task="reasoning"):
        role = messages[0]["content"]
        calls.append(task)
        if "مدقق" in role:
            return "سليمة"
        if "باحث" in role:
            return "السعر 100 جنيه"
        return "السعر 200 جنيه"

    orch = Orchestrator(fake_llm)
    result = orch.council("كم سعر المنتج؟ تحلل السوق", roles=["researcher", "coder"])
    assert result["conflicts"], "numeric conflict must be detected locally"
    assert result["final"]
    assert set(result["answers"]) == {"researcher", "coder"}
    assert all(key in AGENTS for key in result["roles"])


def test_council_runs_specialists_concurrently_and_preserves_role_order():
    import sys
    import threading
    import time
    sys.path.insert(0, str(Path("modules/core").resolve()))
    from loky_agents import Orchestrator

    rendezvous = threading.Barrier(2)
    reached = []

    def fake_llm(messages, task="reasoning"):
        prompt = messages[0]["content"]
        if "أنت باحث دقيق" in prompt:
            rendezvous.wait(timeout=2)
            time.sleep(0.04)  # Finish after coder to prove output order is not completion order.
            reached.append("researcher")
            return "معلومة بحثية."
        if "أنت مهندس برمجيات خبير" in prompt:
            rendezvous.wait(timeout=2)
            reached.append("coder")
            return "معلومة برمجية."
        if "رئيس مجلس مراجعة" in prompt:
            return '{"conflicts": [], "agreement": 88}'
        if "وحّد أفضل" in prompt:
            return "النتيجة الموحدة."
        raise AssertionError("unexpected council prompt")

    result = Orchestrator(fake_llm, max_workers=2).council(
        "راجع الخطة", roles=["researcher", "coder"]
    )
    assert set(reached) == {"researcher", "coder"}
    assert list(result["answers"]) == ["researcher", "coder"]
    assert result["final"] == "النتيجة الموحدة."
    assert result["agreement"] == 88
    assert result["errors"] == {}


def test_council_isolates_failed_agent_and_does_not_fake_consensus():
    import sys
    sys.path.insert(0, str(Path("modules/core").resolve()))
    from loky_agents import Orchestrator

    def fake_llm(messages, task="reasoning"):
        prompt = messages[0]["content"]
        if "أنت باحث دقيق" in prompt:
            return "رأي بحثي متاح."
        if "أنت مهندس برمجيات خبير" in prompt:
            raise RuntimeError("provider details must not enter result")
        raise AssertionError("review/synthesis must not run with one surviving opinion")

    result = Orchestrator(fake_llm, max_workers=2).council(
        "راجع الخطة", roles=["researcher", "coder"]
    )
    assert result["answers"] == {"researcher": "رأي بحثي متاح."}
    assert result["errors"] == {"coder": "RuntimeError"}
    assert result["final"] == "رأي بحثي متاح."
    assert result["agreement"] is None


def test_council_reports_incomplete_review_without_consensus_percent():
    import sys
    sys.path.insert(0, str(Path("modules/core").resolve()))
    from loky_agents import Orchestrator, format_council

    def fake_llm(messages, task="reasoning"):
        prompt = messages[0]["content"]
        if "أنت باحث دقيق" in prompt:
            return ""
        if "أنت مهندس برمجيات خبير" in prompt:
            raise ValueError("private provider payload")
        raise AssertionError("no reviewers should be called")

    result = Orchestrator(fake_llm, max_workers=2).council(
        "راجع الخطة", roles=["researcher", "coder"]
    )
    rendered = format_council(result)
    assert result["agreement"] is None
    assert result["errors"] == {"researcher": "EmptyResponse", "coder": "ValueError"}
    assert "مراجعة غير مكتملة" in rendered
    assert "100%" not in rendered
    assert "private provider payload" not in rendered



def test_agent_project_writes_and_test_execution_hit_central_gate_at_effect_boundary():
    source = Path("main.py").read_text(encoding="utf-8")
    write_start = source.index("    def write_project_file(args):")
    write_gate = source.index(
        '_require_agent_tool_permission("fs_write", "write_project_file", _AGENT_WRITE_PROJECT_FILE_DESCRIPTION)',
        write_start,
    )
    write_effect = source.index("path.parent.mkdir(parents=True, exist_ok=True)", write_start)
    assert write_gate < write_effect

    test_start = source.index("    def run_project_tests(args):")
    test_gate = source.index(
        '_require_agent_tool_permission("shell", "run_project_tests", _AGENT_RUN_PROJECT_TESTS_DESCRIPTION)',
        test_start,
    )
    test_effect = source.index("subprocess.run(cmd", test_start)
    assert test_gate < test_effect

    assert "permission='fs_write'" in source
    assert "permission='shell'" in source
    assert 'permission not in {"network", "fs_write", "memory_write", "shell"}' in source
