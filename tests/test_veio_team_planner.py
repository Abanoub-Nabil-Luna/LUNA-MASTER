# -*- coding: utf-8 -*-
"""اختبارات مخطط فرق الوكلاء (المرحلة 2): هدف → فريق مهام بأدوار واعتماديات.

تشمل اختبار تكامل كاملًا مع AgentTeamBoard وLunaSubagentManager الحقيقيين
(مخزن مؤقت في tmp_path) ومنسق مزيف — فيثبت المسار من طلب المستخدم حتى
المراجعة الآلية بلا أي ادعاء كاذب بالإنجاز.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from luna_agent_teams import AgentTeamBoard  # noqa: E402
from luna_subagents import LunaSubagentManager  # noqa: E402
from loky_agents import Orchestrator  # noqa: E402
from modules.core.features.veio_team_planner import (  # noqa: E402
    MAX_PLAN_TASKS,
    TeamPlanner,
    TeamPlannerError,
)


class FakeLLM:
    def __init__(self, reply=""):
        self.reply = reply
        self.calls = []

    def __call__(self, messages, task_type=""):
        self.calls.append((messages, task_type))
        return self.reply


class FakeOrchestrator:
    """بديل Orchestrator: نفس الواجهة المستهلكة (llm + run_agent) بلا شبكة."""

    def __init__(self, reply=""):
        self.llm = FakeLLM(reply) if reply else None
        self.agent_calls = []

    def run_agent(self, key, task, context=""):
        self.agent_calls.append((key, task, context))
        return "سليمة" if key == "verifier" else "نتيجة الوكيل"


def _board(tmp_path, orchestrator=None):
    manager = LunaSubagentManager(tmp_path / "subagent_tasks.json")
    if orchestrator is not None:
        manager.bind_orchestrator(orchestrator)
    board = AgentTeamBoard(manager, tmp_path / "agent_teams.json")
    if orchestrator is not None:
        board.bind_orchestrator(orchestrator)
    return board


GOOD_PLAN = ('{"tasks":['
             '{"role":"researcher","task":"اجمع متطلبات البحث وحدد النواقص","depends_on":[]},'
             '{"role":"coder","task":"اكتب الكود وفق المتطلبات المرقمة","depends_on":[0]},'
             '{"role":"code_reviewer","task":"راجع الكود الناتج والاختبارات","depends_on":[1]}]}')


# --- التخطيط عبر النموذج -----------------------------------------------------------------

def test_plan_creates_team_with_roles_and_dependencies(tmp_path):
    orch = FakeOrchestrator(reply=GOOD_PLAN)
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    team = planner.plan("ابنِ وحدة مصادقة مع اختبارات")
    assert team["status"] == "draft"  # التخطيط ينشئ الفريق؛ التشغيل أمر منفصل صريح
    roles = [entry["role"] for entry in team["tasks"]]
    assert roles == ["researcher", "coder", "code_reviewer"]
    assert team["tasks"][1]["depends_on"] == [team["tasks"][0]["id"]]
    assert team["tasks"][2]["depends_on"] == [team["tasks"][1]["id"]]


def test_plan_passes_bounded_conversation_history_to_tasks(tmp_path):
    orch = FakeOrchestrator(reply=GOOD_PLAN)
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    history = [{"role": "user", "content": "قررنا استخدام SQLite للتخزين المحلي"}]
    team = planner.plan("ابنِ وحدة مصادقة", history=history)
    manager = planner.board.manager
    sub = manager.get(team["tasks"][0]["id"])
    assert "SQLite" in sub["context"]


def test_plan_rejects_unknown_roles_and_forward_dependencies(tmp_path):
    bad = ('{"tasks":['
           '{"role":"wizard","task":"دور غير موجود يُسقط","depends_on":[]},'
           '{"role":"researcher","task":"مهمة صالحة تبقى","depends_on":[3,0]},'
           '{"role":"verifier","task":"محجوز للمراجعة لا يُسند","depends_on":[]}]}')
    orch = FakeOrchestrator(reply=bad)
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    team = planner.plan("هدف اختبار الأدوار الغريبة")
    roles = [entry["role"] for entry in team["tasks"]]
    assert roles == ["researcher"]  # السقوط الحتمي يكمل بعد إسقاط غير الصالح


def test_plan_caps_tasks_at_limit(tmp_path):
    many = ",".join(
        f'{{"role":"writer","task":"مهمة كتابة رقم {i} بتوصيف كافٍ","depends_on":[]}}'
        for i in range(12)
    )
    orch = FakeOrchestrator(reply='{"tasks":[' + many + "]}")
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    team = planner.plan("هدف بكثير من المهام")
    assert len(team["tasks"]) <= MAX_PLAN_TASKS


# --- السقوط الحتمي -----------------------------------------------------------------------

def test_plan_without_model_falls_back_to_deterministic_chain(tmp_path):
    orch = FakeOrchestrator(reply="")  # بلا llm إطلاقًا
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    team = planner.plan("هدف بلا نموذج تخطيط")
    roles = [entry["role"] for entry in team["tasks"]]
    assert roles == ["researcher", "planner"]
    assert team["tasks"][1]["depends_on"] == [team["tasks"][0]["id"]]


def test_plan_with_torn_json_falls_back_and_still_creates_team(tmp_path):
    orch = FakeOrchestrator(reply='{"tasks":[{"role":"researcher","task":')
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    team = planner.plan("هدف بمخرجات تالفة")
    assert len(team["tasks"]) == 2


def test_empty_goal_is_rejected_before_any_creation(tmp_path):
    planner = TeamPlanner(_board(tmp_path))
    with pytest.raises(TeamPlannerError):
        planner.plan("   ")
    assert planner.board.list() == []


# --- التكامل الكامل حتى المراجعة -----------------------------------------------------------

def test_full_team_run_reaches_reviewed_completion(tmp_path):
    orch = FakeOrchestrator(reply=GOOD_PLAN)
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    team = planner.plan("ابنِ وحدة مصادقة مع اختبارات")
    assert team["status"] == "draft"
    final = planner.board.run_team(team["id"])
    assert final["status"] == "completed"
    assert all(entry["state"] == "completed" for entry in final["tasks"])
    assert final["review_output"] == "سليمة"
    assert any(key == "verifier" for key, _, _ in orch.agent_calls)


def test_failed_task_skips_dependents_and_reports_honestly(tmp_path):
    class FailingOrchestrator(FakeOrchestrator):
        def run_agent(self, key, task, context=""):
            if key == "coder":
                raise RuntimeError("ProviderDown")
            return super().run_agent(key, task, context)

    orch = FailingOrchestrator(reply=GOOD_PLAN)
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    team = planner.plan("هدف سيفشل في منتصفه")
    final = planner.board.run_team(team["id"])
    assert final["status"] == "failed"
    by_role = {entry["role"]: entry["state"] for entry in final["tasks"]}
    assert by_role["coder"] == "failed"
    assert by_role["code_reviewer"] == "skipped"  # اعتماديته فشلت — لا وهم بالنجاح


# --- واجهة الحالة -------------------------------------------------------------------------

def test_status_lines_reflect_real_states(tmp_path):
    orch = FakeOrchestrator(reply=GOOD_PLAN)
    planner = TeamPlanner(_board(tmp_path, orch), orch)
    team = planner.plan("هدف لعرض الحالة")
    text = planner.status_lines(team["id"])
    assert "الهدف: هدف لعرض الحالة" in text
    assert "[researcher]" in text and "[coder]" in text
    assert "يعتمد على 1 مهمة" in text
    final = planner.board.run_team(team["id"])
    text = planner.status_lines(final["id"])
    assert "أكتملت بمراجعة" in text
    assert "مراجعة المدقق: سليمة" in text


def test_recent_teams_text_is_honest_when_empty(tmp_path):
    planner = TeamPlanner(_board(tmp_path))
    assert planner.recent_teams_text() == "لا توجد فرق سابقة بعد."


def test_planner_uses_existing_role_registry_only():
    from loky_agents import AGENTS
    from modules.core.features.veio_team_planner import _VALID_ROLES
    assert "verifier" not in _VALID_ROLES  # المراجعة الآلية تبقى من المنسق الحالي
    assert set(_VALID_ROLES) == set(AGENTS) - {"verifier"}  # بلا أدوار مخترعة
