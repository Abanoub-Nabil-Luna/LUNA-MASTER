from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_agent_teams import (  # noqa: E402
    MAX_MESSAGES_PER_TEAM,
    AgentTeamBoard,
    AgentTeamError,
    SubagentProviderRegistry,
)
from luna_subagents import LunaSubagentManager  # noqa: E402
from loky_agents import Orchestrator  # noqa: E402


class FakeRouter:
    """يسجل purpose/max_tokens لكل نداء — يثبت اختيار مسار مختلف لكل دور."""

    def __init__(self, fail_purposes=()):
        self.calls = []
        self.fail_purposes = set(fail_purposes)

    def complete(self, messages, *, temperature=0.7, max_tokens=2048,
                 purpose="chat", allow_cloud=True):
        self.calls.append({"purpose": purpose, "max_tokens": max_tokens,
                           "allow_cloud": allow_cloud})
        if purpose in self.fail_purposes:
            raise RuntimeError("provider down")
        return f"رد من مسار {purpose}"


def make_team(tmp_path, fail_purposes=(), allow_cloud_fn=None):
    router = FakeRouter(fail_purposes)
    registry = SubagentProviderRegistry(router, allow_cloud_fn=allow_cloud_fn)
    registry.register("coder", purpose="agent_coder", max_tokens=777)
    registry.register("researcher", purpose="agent_research", max_tokens=2000)

    def default_llm(messages, task_type):
        return "سليمة"

    orchestrator = Orchestrator(default_llm)
    orchestrator.bind_provider_registry(registry)
    manager = LunaSubagentManager(tmp_path / "tasks.json", orchestrator=orchestrator)
    board = AgentTeamBoard(manager, tmp_path / "teams.json", orchestrator=orchestrator)
    return board, router, orchestrator


def test_provider_registry_routes_each_role_to_its_own_path(tmp_path):
    board, router, _ = make_team(tmp_path, allow_cloud_fn=lambda: False)
    llm_coder = board.orchestrator._llm_for("coder")
    llm_researcher = board.orchestrator._llm_for("researcher")
    assert callable(llm_coder) and callable(llm_researcher)

    assert llm_coder([{"role": "user", "content": "اكتب دالة"}], "code") == "رد من مسار agent_coder"
    assert llm_researcher([{"role": "user", "content": "ابحث"}], "reasoning") == "رد من مسار agent_research"
    purposes = [call["purpose"] for call in router.calls]
    assert purposes == ["agent_coder", "agent_research"]
    assert router.calls[0]["max_tokens"] == 777
    # وضع الخصوصية يُمرَّر فعليًا إلى الموجّه — لا تجاوز للبوابة.
    assert all(call["allow_cloud"] is False for call in router.calls)

    assert board.orchestrator._llm_for("writer") is not None
    registry = SubagentProviderRegistry()
    assert registry.llm_for("writer") is None
    registry.register("writer")
    assert registry.llm_for("writer") is None  # بلا راوتر مربوط
    with pytest.raises(AgentTeamError):
        registry.register("verifier")
    with pytest.raises(AgentTeamError):
        registry.register("no_such_role")
    with pytest.raises(AgentTeamError):
        registry.register("coder", purpose="Not-Valid!")


def test_unregistered_role_falls_back_to_default_llm(tmp_path):
    calls = []

    def default_llm(messages, task_type):
        calls.append(task_type)
        return "من النموذج الافتراضي"

    orchestrator = Orchestrator(default_llm)
    registry = SubagentProviderRegistry(FakeRouter())
    orchestrator.bind_provider_registry(registry)
    assert orchestrator.run_agent("writer", "اكتب شيئًا") == "من النموذج الافتراضي"
    assert calls == ["writing"]


def test_exit_criterion_two_specialists_on_different_models_with_review(tmp_path):
    board, router, orchestrator = make_team(tmp_path)
    team = board.create_team("بناء ميزة مع بحث مرافق")
    coder = board.add_task(team["id"], "coder", "اكتب الدالة")
    researcher = board.add_task(team["id"], "researcher", "ابحث عن المصادر",
                                depends_on=[coder["id"]])
    assert coder["id"] != researcher["id"]
    assert researcher["depends_on"] == [coder["id"]]

    result = board.run_team(team["id"], max_workers=2)
    assert result["status"] == "completed"
    assert result["review_output"] == "سليمة"
    assert result["review_at"]

    purposes = [call["purpose"] for call in router.calls]
    # مساران مختلفان لكل دور + مراجعة verifier على المسار الافتراضي (reasoning).
    assert purposes[0] == "agent_coder"
    assert purposes[1] == "agent_research"
    states = {item["role"]: item["state"] for item in result["tasks"]}
    assert states == {"coder": "completed", "researcher": "completed"}
    # الاعتمادية احترمت الترتيب: الباحث اشتغل بعد اكتمال المبرمج.
    coder_calls = [c for c in router.calls if c["purpose"] == "agent_coder"]
    research_calls = [c for c in router.calls if c["purpose"] == "agent_research"]
    assert len(coder_calls) == 1 and len(research_calls) == 1


def test_dependency_failure_skips_dependents_and_blocks_completion_review(tmp_path):
    board, router, _ = make_team(tmp_path, fail_purposes={"agent_research"})
    team = board.create_team("فريق فيه فشل")
    coder = board.add_task(team["id"], "coder", "اكتب")
    researcher = board.add_task(team["id"], "researcher", "ابحث")
    writer = board.add_task(team["id"], "writer", "لخص النتائج",
                            depends_on=[researcher["id"]])
    result = board.run_team(team["id"])
    assert result["status"] == "failed"
    states = {item["id"]: item["state"] for item in result["tasks"]}
    assert states[coder["id"]] == "completed"
    assert states[researcher["id"]] == "failed"
    assert states[writer["id"]] == "skipped"
    assert result["review_output"] == ""


def test_stop_cancels_queued_tasks_and_marks_team_stopped(tmp_path):
    board, router, _ = make_team(tmp_path)
    team = board.create_team("فريق للتوقف")
    board.add_task(team["id"], "coder", "أول")
    board.add_task(team["id"], "researcher", "ثانٍ")
    stopped = board.stop(team["id"])
    assert stopped["status"] == "stopped"
    assert stopped["cancelled_tasks"] == 2
    detail = board.team(team["id"])
    assert all(item["state"] == "cancelled" for item in detail["tasks"])
    with pytest.raises(AgentTeamError):
        board.run_team(team["id"])


def test_fork_from_conversation_history_builds_sanitized_bounded_context(tmp_path):
    board, router, _ = make_team(tmp_path)
    team = board.create_team("فريق fork")
    history = [
        {"role": "user", "content": "المشكلة إن api_key=INPUT_SECRET_123 مش شغال"},
        {"role": "assistant", "content": "جرّبت الحل ده: Bearer CONTEXT_SECRET_456"},
        {"role": "tool", "content": "دور غير مسموح"},
    ]
    with pytest.raises(AgentTeamError):
        board.add_task(team["id"], "coder", "شخّص", fork_history=history)
    entry = board.add_task(team["id"], "coder", "شخّص المشكلة", fork_history=history[:2])
    stored = board.manager.get(entry["id"])
    assert "INPUT_SECRET_123" not in stored["context"]
    assert "CONTEXT_SECRET_456" not in stored["context"]
    assert "user:" in stored["context"] and "assistant:" in stored["context"]
    with pytest.raises(AgentTeamError):
        board.add_task(team["id"], "coder", "تاني", fork_history=[{"role": "user", "content": "x"}] * 41)
    with pytest.raises(AgentTeamError):
        board.add_task(team["id"], "coder", "تالت", depends_on=["sub-" + "0" * 32])


def test_inter_agent_messages_are_bounded_and_validated(tmp_path):
    board, router, _ = make_team(tmp_path)
    team = board.create_team("فريق رسائل")
    coder = board.add_task(team["id"], "coder", "اكتب")
    with pytest.raises(AgentTeamError):
        board.post_message(team["id"], "hacker", coder["id"], "رسالة")
    with pytest.raises(AgentTeamError):
        board.post_message(team["id"], "luna", "sub-" + "9" * 32, "رسالة")
    with pytest.raises(AgentTeamError):
        board.post_message(team["id"], "luna", coder["id"], "   ")
    posted = board.post_message(team["id"], "luna", coder["id"], "ركّز على الأداء")
    assert posted["from"] == "luna" and posted["to"] == coder["id"]
    for index in range(MAX_MESSAGES_PER_TEAM):
        board.post_message(team["id"], "luna", coder["id"], f"رسالة {index}")
    messages = board.messages_for(team["id"])
    assert len(messages) == MAX_MESSAGES_PER_TEAM
    assert messages[0]["text"] != "ركّز على الأداء"
    assert board.messages_for(team["id"], coder["id"])[0]["to"] == coder["id"]


def test_reload_marks_running_team_stopped_and_preserves_completed(tmp_path):
    board, router, _ = make_team(tmp_path)
    done = board.create_team("فريق مكتمل")
    board.add_task(done["id"], "coder", "اكتب")
    board.run_team(done["id"])

    stopped = board.create_team("فريق انقطع")
    board.add_task(stopped["id"], "coder", "اكتب")
    payload = json.loads(board.teams_path.read_text(encoding="utf-8"))
    for row in payload["teams"]:
        if row["id"] == stopped["id"]:
            row["status"] = "running"
    board.teams_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    reloaded = AgentTeamBoard(board.manager, board.teams_path)
    statuses = {row["id"]: row for row in reloaded.list(10)}
    assert statuses[done["id"]]["status"] == "completed"
    assert statuses[done["id"]]["reviewed"] is True
    assert statuses[stopped["id"]]["status"] == "stopped"


def test_active_teams_discovery_and_bounds(tmp_path):
    board, router, _ = make_team(tmp_path)
    assert board.active() == []
    team = board.create_team("هدف طويل " * 100)
    assert len(team["goal"]) <= 300
    entry = board.add_task(team["id"], "coder", "اكتب")
    assert entry["id"].startswith("sub-")
    empty = board.create_team("فريق فاضي")
    with pytest.raises(AgentTeamError):
        board.run_team(empty["id"])
    listing = board.list(5)
    assert listing[0]["id"] == empty["id"]
    by_id = {row["id"]: row for row in listing}
    assert by_id[team["id"]]["tasks"] == 1


def test_team_tools_are_registered_with_fail_closed_consent(tmp_path):
    from luna_capability_runtime import CapabilityRuntime

    class FakeOrch:
        def run_agent(self, role, task, context):
            return "سليمة"

    runtime = CapabilityRuntime(project_root=tmp_path)
    runtime.bind_agent_orchestrator(FakeOrch())
    specs = {item["name"]: item for item in runtime.tool_specs()}
    expected = {
        "create_luna_agent_team",
        "add_luna_team_task",
        "run_luna_agent_team",
        "list_luna_agent_teams",
        "stop_luna_agent_team",
        "post_luna_team_message",
    }
    assert expected <= set(specs)
    assert specs["create_luna_agent_team"]["always_confirm"] is True
    assert specs["create_luna_agent_team"]["permission"] == "fs_write"
    assert specs["run_luna_agent_team"]["risk"] == "costly"
    assert specs["run_luna_agent_team"]["always_confirm"] is True
    assert specs["list_luna_agent_teams"]["risk"] == "read"
    assert specs["list_luna_agent_teams"]["always_confirm"] is False

    created = json.loads(specs["create_luna_agent_team"]["fn"]({"goal": "هدف الاختبار"}))
    added = json.loads(specs["add_luna_team_task"]["fn"]({
        "team_id": created["id"], "role": "coder", "task": "اكتب دالة",
        "fork_history": [{"role": "user", "content": "السياق"}],
    }))
    assert added["role"] == "coder"
    ran = json.loads(specs["run_luna_agent_team"]["fn"]({"team_id": created["id"]}))
    assert ran["status"] == "completed"
    listed = json.loads(specs["list_luna_agent_teams"]["fn"]({}))
    assert listed[0]["id"] == created["id"] and listed[0]["reviewed"] is True


def test_run_team_auto_registers_unregistered_roles_for_provider_routing(tmp_path):
    """فريق بأدوار غير مسجلة: التشغيل يسجلها في السجل الموجود بـpurpose لكل دور."""
    board, router, orchestrator = make_team(tmp_path)
    registry = orchestrator._providers
    assert registry.llm_for("planner") is None
    team = board.create_team("هدف اختبار التسجيل التلقائي")
    board.add_task(team["id"], "planner", "قسّم المهمة")
    ran = board.run_team(team["id"])
    assert ran["status"] == "completed"
    spec = registry._roles["planner"]
    assert spec["purpose"] == "agent_planner"
    calls = [c for c in router.calls if c["purpose"] == "agent_planner"]
    assert calls, "الدور المفهرس يجب أن يمشي عبر purpose خاص به في ModelRouter"


def test_run_team_role_routing_survives_unknown_role_and_verifier(tmp_path):
    """verifier محجوز وأي فشل تسجيل يسقط على الـllm الافتراضي — لا انهيار تشغيل."""
    board, _router, orchestrator = make_team(tmp_path)
    registry = orchestrator._providers
    team = board.create_team("هدف اختبار الأدوار المحجوزة")
    board.add_task(team["id"], "coder", "نفّذ كودًا")
    ran = board.run_team(team["id"])
    assert ran["status"] == "completed"
    assert "verifier" not in registry._roles
