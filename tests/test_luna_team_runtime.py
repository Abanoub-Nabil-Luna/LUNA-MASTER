from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))
sys.path.insert(0, str(ROOT / "modules" / "core" / "agents"))

from luna_team_runtime import (  # noqa: E402
    TeamRuntime,
    TeamRuntimeError,
    configure,
    reset,
)
from luna_agent_teams import AgentTeamError  # noqa: E402
from luna_subagents import LunaSubagentManager  # noqa: E402


class FakeOrchestrator:
    """منسق مزيف بعقد run_agent الحقيقي — يثبت التوصيل بلا شبكة ولا مزود."""

    def __init__(self, plan=None, fail_roles=(), verifier_reply="سليمة"):
        self.plan = plan if plan is not None else [
            {"role": "researcher", "task": "اجمع الحقائق", "depends_on": []},
            {"role": "coder", "task": "اكتب الكود", "depends_on": [0]},
        ]
        self.fail_roles = set(fail_roles)
        self.verifier_reply = verifier_reply
        self.calls = []

    def run_agent(self, key, task, context=""):
        self.calls.append(key)
        if key in self.fail_roles:
            raise RuntimeError("provider down")
        if key == "planner":
            return json.dumps(self.plan, ensure_ascii=False)
        if key == "verifier":
            return self.verifier_reply
        return f"نتيجة {key}"


class FakeMemory:
    def __init__(self):
        self.observed = []

    def observe(self, text, source="chat"):
        self.observed.append({"text": text, "source": source})


def make_runtime(tmp_path, orchestrator=None, memory=None):
    return TeamRuntime(
        orchestrator=orchestrator or FakeOrchestrator(),
        memory=memory,
        teams_path=tmp_path / "teams.json",
        tasks_path=tmp_path / "tasks.json",
    )


def test_create_from_goal_builds_validated_dag(tmp_path):
    plan = [
        {"role": "researcher", "task": "ابحث", "depends_on": []},
        {"role": "not_a_role", "task": "مهمة بدور غير معروف", "depends_on": [0]},
        {"role": "coder", "task": "اكتب", "depends_on": [99]},  # فهرس غير صالح يُهمل
    ]
    rt = make_runtime(tmp_path, orchestrator=FakeOrchestrator(plan=plan))
    created = rt.create_from_goal("هدف الاختبار")
    assert created["status"] == "draft"
    tasks = created["tasks"]
    assert [t["role"] for t in tasks] == ["researcher", "researcher", "coder"]
    # الاعتمادية الأولى مشروطة بالفهرس الصحيح فقط
    assert tasks[1]["depends_on"] == [tasks[0]["id"]]
    assert tasks[2]["depends_on"] == []


def test_run_completes_with_mandatory_verifier_review(tmp_path):
    orch = FakeOrchestrator()
    rt = make_runtime(tmp_path, orchestrator=orch)
    created = rt.create_from_goal("هدف كامل")
    result = rt.run(created["id"])
    assert result["status"] == "completed"
    assert result["review_output"] == "سليمة"
    # المراجعة الإجبارية استُدعيت مرة واحدة عبر المنسق الوحيد
    assert orch.calls.count("verifier") == 1
    summary = rt.result_summary(created["id"])
    assert all(t["state"] == "completed" for t in summary["tasks"])


def test_failed_agent_fails_team_without_fake_completion(tmp_path):
    orch = FakeOrchestrator(fail_roles={"coder"})
    rt = make_runtime(tmp_path, orchestrator=orch)
    created = rt.create_from_goal("هدف فيه فشل")
    result = rt.run(created["id"])
    assert result["status"] == "failed"
    summary = rt.result_summary(created["id"])
    states = {t["role"]: t["state"] for t in summary["tasks"]}
    assert states["coder"] == "failed"
    assert "review_output" not in result or not result.get("review_output")


def test_planner_failure_falls_back_to_single_task(tmp_path):
    class BrokenPlanner(FakeOrchestrator):
        def run_agent(self, key, task, context=""):
            if key == "planner":
                raise RuntimeError("planner down")
            return super().run_agent(key, task, context)

    rt = make_runtime(tmp_path, orchestrator=BrokenPlanner())
    created = rt.create_from_goal("هدف بلا مخطط")
    assert len(created["tasks"]) == 1
    assert created["tasks"][0]["role"] == "researcher"
    assert rt.run(created["id"])["status"] == "completed"


def test_record_outcome_uses_shared_memory_only_when_bound(tmp_path):
    memory = FakeMemory()
    rt = make_runtime(tmp_path, memory=memory)
    created = rt.create_from_goal("هدف يُحفظ")
    rt.run(created["id"])
    assert rt.record_outcome(created["id"]) is True
    assert len(memory.observed) == 1
    assert memory.observed[0]["source"] == "agent_team"
    assert "هدف يُحفظ" in memory.observed[0]["text"]
    # بلا ذاكرة مربوطة: بلا كتابة صامتة
    rt2 = make_runtime(tmp_path / "b", memory=None)
    created2 = rt2.create_from_goal("هدف آخر")
    rt2.run(created2["id"])
    assert rt2.record_outcome(created2["id"]) is False


def test_run_background_emits_events_and_finishes(tmp_path):
    rt = make_runtime(tmp_path)
    events = []
    done = threading.Event()

    def listener(event):
        events.append(event)
        if event["type"] in {"team_finished", "team_error"}:
            done.set()

    rt.add_listener(listener)
    created = rt.create_from_goal("هدف خلفي")
    rt.run_background(created["id"])
    assert done.wait(timeout=10)
    assert events[0]["type"] == "team_started"
    assert events[-1]["status"] == "completed"
    # لا خيط خلفي ثانٍ لفريق شغال — بعد الانتهاء يُسمح بإعادة المحاولة الصريحة
    assert rt.wait(created["id"], timeout=10) is True


def test_configure_is_fail_closed_and_singleton():
    reset()
    with pytest.raises(TypeError):
        configure()  # orchestrator مطلوب
    with pytest.raises(TypeError):
        configure(orchestrator=object(), not_a_service=1)  # بلا أسماء غريبة
    rt = configure(orchestrator=FakeOrchestrator())
    assert rt is configure.__globals__["_RUNTIME"]
    assert rt is not None
    reset()
    assert configure.__globals__["runtime"]() is None


def test_empty_goal_and_missing_tasks_are_rejected(tmp_path):
    rt = make_runtime(tmp_path)
    with pytest.raises(TeamRuntimeError):
        rt.plan("   ")
    with pytest.raises(AgentTeamError):
        rt.board.create_team("")

class BindableOrchestrator(FakeOrchestrator):
    def __init__(self, plan=None):
        super().__init__(plan=plan)
        self._providers = None

    def bind_provider_registry(self, registry):
        self._providers = registry


def test_team_runtime_reuses_the_orchestrators_single_provider_registry(tmp_path):
    from luna_agent_teams import SubagentProviderRegistry

    orchestrator = BindableOrchestrator()
    shared = SubagentProviderRegistry(router=object())
    rt = TeamRuntime(
        orchestrator=orchestrator,
        registry=shared,
        teams_path=tmp_path / "teams.json",
        tasks_path=tmp_path / "tasks.json",
    )
    assert rt.registry is shared
    assert orchestrator._providers is shared


def test_team_runtime_uses_existing_orchestrator_registry_when_not_explicit(tmp_path):
    from luna_agent_teams import SubagentProviderRegistry

    orchestrator = BindableOrchestrator()
    shared = SubagentProviderRegistry(router=object())
    orchestrator.bind_provider_registry(shared)
    rt = TeamRuntime(
        orchestrator=orchestrator,
        teams_path=tmp_path / "teams.json",
        tasks_path=tmp_path / "tasks.json",
    )
    assert rt.registry is shared
    assert orchestrator._providers is shared


def test_configure_passes_the_shared_registry_into_runtime():
    from luna_agent_teams import SubagentProviderRegistry

    reset()
    shared = SubagentProviderRegistry(router=object())
    orchestrator = BindableOrchestrator()
    rt = configure(orchestrator=orchestrator, registry=shared)
    try:
        assert rt.registry is shared
        assert orchestrator._providers is shared
    finally:
        reset()


def test_main_registers_all_agent_roles_with_purpose_routing_and_shares_registry():
    main_source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "AGENTS as _AGENT_SPECS" in main_source
    assert "AGENT_PROVIDER_REGISTRY.register(_agent_role, purpose=f'agent_{_agent_role}')" in main_source
    assert "registry=AGENT_PROVIDER_REGISTRY" in main_source
    assert "if _agent_role != 'verifier':" in main_source

