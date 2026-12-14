# -*- coding: utf-8 -*-
"""اختبارات مسار طلب المستخدم → تقسيم → فريق (plan_luna_agent_team).

يغطي: إنشاء فريق مسودة بخطة صالحة، اعتماديات DAG بالبناء، رفض الخطة غير
الصالحة، رفض الدور المحجوز، عدم إنشاء فريق عند فشل التخطيط، وقفل الفريق
عند فشل إضافة مهمة، وعدم تشغيل أي مهمة تلقائيًا.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_agent_teams import AgentTeamBoard  # noqa: E402
from luna_capability_runtime import CapabilityRuntime  # noqa: E402
from luna_subagents import LunaSubagentManager  # noqa: E402


class FakePlanningOrchestrator:
    """منسق اختبار: يعيد خطة محددة من الاختبار عبر وكيل التخطيط."""

    def __init__(self, reply: str):
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def run_agent(self, key: str, task: str, context: str = "") -> str:
        self.calls.append((key, task))
        return self.reply


class FailingAddManager(LunaSubagentManager):
    """مدير مهام فشل إنشاء المهمة الثالثة — لإثبات قفل الفريق عند العطل."""

    def __init__(self, *args, fail_on_call: int = 3, **kwargs):
        super().__init__(*args, **kwargs)
        self.fail_on_call = fail_on_call
        self._create_calls = 0

    def create(self, role, task, context=""):
        self._create_calls += 1
        if self._create_calls >= self.fail_on_call:
            raise RuntimeError("storage failure")
        return super().create(role, task, context)


def make_runtime(tmp_path, orchestrator, manager_cls=LunaSubagentManager) -> CapabilityRuntime:
    runtime = CapabilityRuntime(project_root=tmp_path)
    manager = manager_cls(tmp_path / "tasks.json", orchestrator=orchestrator)
    board = AgentTeamBoard(manager, tmp_path / "teams.json", orchestrator=orchestrator)
    runtime._subagent_manager = manager
    runtime._team_board = board
    runtime._agent_orchestrator = orchestrator
    return runtime


def team_specs(runtime: CapabilityRuntime) -> dict:
    return {spec["name"]: spec for spec in runtime.tool_specs() if "team" in spec["name"]}


def plan_reply(*tasks: dict) -> str:
    return json.dumps({"tasks": list(tasks)}, ensure_ascii=False)


def test_plan_tool_registered_with_costly_confirmation():
    runtime = CapabilityRuntime(project_root=Path(__file__).resolve().parent)
    specs = team_specs(runtime)
    assert "plan_luna_agent_team" in specs
    spec = specs["plan_luna_agent_team"]
    assert spec["risk"] == "costly"
    assert spec["always_confirm"] is True
    assert spec["local_only"] is False


def test_plan_creates_draft_team_with_dag_dependencies(tmp_path):
    reply = plan_reply(
        {"role": "researcher", "task": "اجمع المصادر", "depends_on": []},
        {"role": "coder", "task": "اكتب الكود", "depends_on": [0]},
        {"role": "analyst", "task": "حلل النتائج", "depends_on": [0, 1]},
    )
    orchestrator = FakePlanningOrchestrator(reply)
    runtime = make_runtime(tmp_path, orchestrator)
    spec = team_specs(runtime)["plan_luna_agent_team"]

    result = json.loads(spec["fn"]({"goal": "بناء ميزة كاملة"}))

    assert result["team"]["status"] == "draft"
    assert [row["role"] for row in result["tasks"]] == ["researcher", "coder", "analyst"]
    assert result["tasks"][1]["depends_on"] == [0]
    assert result["tasks"][2]["depends_on"] == [0, 1]
    assert orchestrator.calls[0][0] == "planner"
    # لا شيء يعمل تلقائيًا: كل مهام الفريق ما زالت في قائمة الانتظار ولم تُشغَّل.
    detail = runtime._team_board.team(result["team"]["id"])
    assert detail["status"] == "draft"
    assert all(row["state"] == "queued" for row in detail["tasks"])


def test_plan_clamps_task_count_and_drops_invalid_dependency_indices(tmp_path):
    tasks = [{"role": "writer", "task": f"مهمة {i}", "depends_on": [99, -1]} for i in range(6)]
    orchestrator = FakePlanningOrchestrator(plan_reply(*tasks))
    runtime = make_runtime(tmp_path, orchestrator)
    spec = team_specs(runtime)["plan_luna_agent_team"]

    result = json.loads(spec["fn"]({"goal": "هدف الاختبار", "max_tasks": 4}))

    assert len(result["tasks"]) == 4
    assert all(row["depends_on"] == [] for row in result["tasks"])


def test_plan_rejects_reserved_role_and_garbage_output_without_creating_team(tmp_path):
    for reply in (
        plan_reply({"role": "verifier", "task": "مراجعة", "depends_on": []},
                  {"role": "coder", "task": "كود", "depends_on": []}),
        "لست متأكدًا، لا توجد خطة",
    ):
        runtime = make_runtime(tmp_path, FakePlanningOrchestrator(reply))
        spec = team_specs(runtime)["plan_luna_agent_team"]
        with pytest.raises(ValueError):
            spec["fn"]({"goal": "هدف مرفوض"})
        assert runtime._team_board.list() == []


def test_plan_requires_orchestrator_and_valid_goal(tmp_path):
    runtime = make_runtime(tmp_path, FakePlanningOrchestrator(plan_reply()))
    runtime._agent_orchestrator = None
    spec = team_specs(runtime)["plan_luna_agent_team"]
    with pytest.raises(ValueError):
        spec["fn"]({"goal": "هدف بلا منسق"})

    runtime2 = make_runtime(tmp_path, FakePlanningOrchestrator(plan_reply()))
    spec2 = team_specs(runtime2)["plan_luna_agent_team"]
    with pytest.raises(ValueError):
        spec2["fn"]({"goal": ""})
    with pytest.raises(ValueError):
        spec2["fn"]({"goal": "x" * 301})


def test_plan_locks_team_when_task_creation_fails_midway(tmp_path):
    reply = plan_reply(
        {"role": "coder", "task": "أولًا", "depends_on": []},
        {"role": "writer", "task": "ثانيًا", "depends_on": []},
        {"role": "analyst", "task": "ثالثًا", "depends_on": [0]},
    )
    orchestrator = FakePlanningOrchestrator(reply)
    runtime = make_runtime(tmp_path, orchestrator, manager_cls=lambda *a, **k: FailingAddManager(*a, fail_on_call=3, **k))
    spec = team_specs(runtime)["plan_luna_agent_team"]

    with pytest.raises(RuntimeError):
        spec["fn"]({"goal": "هدف يفشل في المنتصف"})

    teams = runtime._team_board.list()
    assert len(teams) == 1
    assert teams[0]["status"] == "stopped"
    assert "storage" in teams[0]["note"] or teams[0]["note"]
