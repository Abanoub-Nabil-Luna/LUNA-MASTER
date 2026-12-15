# -*- coding: utf-8 -*-
"""TeamRuntime — التوصيل التشغيلي لفرق الوكلاء (الدفعة 1: أساس الربط).

الفجوة: AgentTeamBoard وLunaSubagentManager وSubagentProviderRegistry كلها
موجودة ومختبرة، لكن لا شيء في مسار التشغيل الحي يبنيها أو يشغّلها (في main.py
لا يُستورد من luna_agent_teams إلا SubagentProviderRegistry). هذه الوحدة لا
تعيد بناء أي شيء: هي واجهة تشغيل رقيقة فوق الأنظمة الثلاثة الموجودة، بمنسق
واحد وسجل مزودين واحد وذاكرة عامة واحدة.

العقد:
* configure(**services) — ربط fail-closed بنمط الوحدات الأخرى: يقبل أسماء
  معروفة فقط، ويرفض الناقص والزائد، ويبني Runtime وحيدًا.
* create_from_goal(goal, fork_history=None) — يخطط عبر وكيل planner الموجود
  في loky_agents.AGENTS، ويحوّل الخطة إلى DAG مهام على اللوحة الموجودة
  (اعتماديات بالفهرس فقط، أدوار غير معروفة تُستبدل بـresearcher، وبلا خطة
  يبقى فريق مهمة واحدة) — ثم تُشغَّل عبر run_team الموجودة بمراجعة verifier
  الإجبارية القائمة.
* run_background(team_id, ...) — يشتغل في خيط واحد خلفي بلا واجهة Qt،
  مع أحداث للاستهلاك لاحقًا (واجهة الفرق تأتي في دفعة الواجهة).
* record_outcome(team_id) — يحفظ ملخص الفريق في الذاكرة العامة المشتركة
  عبر الكائن المربوط فقط (بلا كتابة صامتة): يعتمد observe(text, source=)
  وهو نفس العقد المستخدم في main.py مع MEMORY_PLUS.

لا موجّه ثانٍ، ولا مدير مهام ثانٍ، ولا ذاكرة ثانية — كل التنفيذ عبر
ModelRouter الحالي وAgentTeamBoard الحالي.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Callable

from loky_agents import AGENTS
from loky_safety_net import sanitize_log_text
from luna_agent_teams import (
    MAX_TEAM_TASKS,
    AgentTeamBoard,
    AgentTeamError,
    SubagentProviderRegistry,
)
from luna_subagents import LunaSubagentManager

MAX_PLAN_TASKS = min(8, MAX_TEAM_TASKS)
MAX_PLAN_JSON_CHARS = 8_000
FALLBACK_ROLE = "researcher"
DEFAULT_MAX_WORKERS = 2
MAX_MEMORY_CHARS = 1_500

_REQUIRED_SERVICE_KEYS = (
    "orchestrator",
)
_KNOWN_SERVICE_KEYS = (
    "orchestrator",
    "router",
    "allow_cloud_fn",
    "memory",
    "teams_path",
    "tasks_path",
    "registry",
)


class TeamRuntimeError(ValueError):
    """خطأ عقد TeamRuntime — يُرفع قبل أي حالة تتغير."""


def _extract_json_array(text: Any) -> list:
    """أول مصفوفة JSON داخل رد النموذج — بلا ثقة: أي كسر يعود قائمة فارغة."""
    raw = str(text or "")
    if len(raw) > MAX_PLAN_JSON_CHARS:
        raw = raw[:MAX_PLAN_JSON_CHARS]
    start = raw.find("[")
    end = raw.rfind("]")
    if start < 0 or end <= start:
        return []
    try:
        parsed = json.loads(raw[start:end + 1])
    except (json.JSONDecodeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _clean_role(value: Any) -> str:
    role = str(value or "").strip().lower()
    return role if role in AGENTS else ""


def _clean_task(value: Any) -> str:
    return str(sanitize_log_text(str(value or ""))).strip()[:2_000]


def _build_planner_prompt(goal: str) -> str:
    roles = ", ".join(sorted(AGENTS))
    return (
        f"الهدف:\n{goal}\n\n"
        f"قسّم الهدف إلى {MAX_PLAN_TASKS} مهام كحد أقصى. الأدوار المتاحة: {roles}.\n"
        'أعد مصفوفة JSON فقط، كل عنصر {"role": "...", "task": "...", "depends_on": [أرقام فهرس المهام السابقة]}. '
        "لا تكتب أي شيء خارج المصفوفة."
    )


class TeamRuntime:
    """واجهة تشغيل واحدة فوق الموجود: لوحة + مدير مهام + سجل مزودين + ذاكرة عامة."""

    def __init__(
        self,
        orchestrator: Any,
        router: Any = None,
        allow_cloud_fn: Callable[[], bool] | None = None,
        memory: Any = None,
        teams_path: str | Path | None = None,
        tasks_path: str | Path | None = None,
        registry: Any = None,
        manager: Any = None,
        board: Any = None,
    ) -> None:
        if orchestrator is None:
            raise TeamRuntimeError("منسق الوكلاء مطلوب — لا يوجد منسق ثانٍ.")
        self.orchestrator = orchestrator
        self.memory = memory
        # Share the orchestrator's live registry; never create a shadow registry
        # that the manager will not actually consult.
        existing_registry = getattr(orchestrator, "_providers", None)
        self.registry = (
            registry if registry is not None
            else existing_registry if existing_registry is not None
            else SubagentProviderRegistry(router, allow_cloud_fn=allow_cloud_fn)
        )
        bind_registry = getattr(orchestrator, "bind_provider_registry", None)
        if callable(bind_registry) and existing_registry is not self.registry:
            bind_registry(self.registry)
        self.manager = manager or LunaSubagentManager(tasks_path, orchestrator=orchestrator)
        self.board = board or AgentTeamBoard(self.manager, teams_path, orchestrator=orchestrator)
        self._threads: dict[str, threading.Thread] = {}
        self._threads_lock = threading.Lock()
        self._listeners: list[Callable[[dict], None]] = []
        self._listeners_lock = threading.Lock()

    # ---- أحداث للواجهة (دفعة لاحقة) والاختبارات ----

    def add_listener(self, listener: Callable[[dict], None]) -> None:
        with self._listeners_lock:
            self._listeners.append(listener)

    def _emit(self, event: dict) -> None:
        with self._listeners_lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener(event)
            except Exception:
                continue  # مستمع معطوب لا يوقف الفريق

    # ---- التخطيط والإنشاء ----

    def plan(self, goal: str, fork_history: list[dict] | None = None) -> list[dict]:
        """خطة محدودة من وكيل planner الحالي — وبلا خطة صالحة: مهمة researcher واحدة."""
        goal_text = str(sanitize_log_text(str(goal or ""))).strip()
        if not goal_text:
            raise TeamRuntimeError("الهدف مطلوب.")
        prompt = _build_planner_prompt(goal_text)
        try:
            reply = self.orchestrator.run_agent("planner", prompt, "")
        except Exception as exc:
            self._emit({"type": "plan_fallback", "reason": type(exc).__name__})
            reply = ""
        raw_items = _extract_json_array(reply)
        plan: list[dict] = []
        for item in raw_items[:MAX_PLAN_TASKS]:
            if not isinstance(item, dict):
                continue
            role = _clean_role(item.get("role")) or FALLBACK_ROLE
            task = _clean_task(item.get("task"))
            if not task:
                continue
            deps: list[int] = []
            for dep in item.get("depends_on") or []:
                try:
                    index = int(dep)
                except (TypeError, ValueError):
                    continue
                if 0 <= index < len(plan):  # الاعتماد للأمام فقط: بلا دورات
                    if index not in deps:
                        deps.append(index)
            plan.append({"role": role, "task": task, "depends_on": deps})
        if not plan:
            plan = [{"role": FALLBACK_ROLE, "task": goal_text[:2_000], "depends_on": []}]
        return plan

    def create_from_goal(self, goal: str, fork_history: list[dict] | None = None,
                         plan: list[dict] | None = None) -> dict:
        """ينشئ فريقًا على اللوحة الموجودة ويعيد ملخصه في حالة draft."""
        summary = self.board.create_team(goal)
        team_id = summary["id"]
        brief = str(sanitize_log_text(str(goal or ""))).strip()[:500]
        entries: list[dict] = []
        try:
            for step in (plan if plan is not None else self.plan(goal, fork_history)):
                dep_ids = [entries[i]["id"] for i in step.get("depends_on", []) if 0 <= i < len(entries)]
                try:
                    entry = self.board.add_task(
                        team_id, step["role"], step["task"],
                        context=brief, depends_on=dep_ids, fork_history=fork_history,
                    )
                except AgentTeamError:
                    if entries:
                        # المهمة فشلت إنشاؤها (حد/نص) — استمر بالباقي بدل إسقاط الفريق.
                        continue
                    raise
                entries.append(entry)
            if not entries:
                raise AgentTeamError("لا توجد مهام صالحة في الخطة.")
        except Exception:
            try:
                self.board.stop(team_id)
            except Exception:
                pass
            raise
        return {**self.board.team(team_id), "task_ids": [e["id"] for e in entries]}

    # ---- التشغيل ----

    def run(self, team_id: str, max_workers: int = DEFAULT_MAX_WORKERS) -> dict:
        """تشغيل متزامن (نفس عقد run_team) — يستدعي المراجعة الإجبارية عند الاكتمال."""
        result = self.board.run_team(team_id, max_workers=max_workers)
        self._emit({"type": "team_finished", "team_id": team_id, "status": result.get("status", "")})
        return result

    def run_background(self, team_id: str, max_workers: int = DEFAULT_MAX_WORKERS) -> dict:
        """تشغيل خلفي في خيط واحد — الواجهة تستهلك الأحداث؛ لا خيطان لفريق واحد."""
        with self._threads_lock:
            existing = self._threads.get(team_id)
            if existing is not None and existing.is_alive():
                raise TeamRuntimeError("الفريق يعمل خلفيًا بالفعل.")
            thread = threading.Thread(
                target=self._background_run,
                args=(team_id, max_workers),
                name=f"luna-team-{team_id[:12]}",
                daemon=True,
            )
            self._threads[team_id] = thread
        thread.start()
        return {"team_id": team_id, "started": True}

    def _background_run(self, team_id: str, max_workers: int) -> None:
        self._emit({"type": "team_started", "team_id": team_id})
        try:
            result = self.run(team_id, max_workers=max_workers)
            status = str(result.get("status", ""))
            if status == "failed":
                self._emit({"type": "team_failed", "team_id": team_id})
            elif status == "completed":
                self.record_outcome(team_id)
        except Exception as exc:
            self._emit({"type": "team_error", "team_id": team_id, "error": type(exc).__name__})

    def wait(self, team_id: str, timeout: float | None = None) -> bool:
        """انتظار انتهاء التشغيل الخلفي — للاختبارات والتشغيل المتزامن الصريح."""
        with self._threads_lock:
            thread = self._threads.get(team_id)
        if thread is None:
            return True
        thread.join(timeout)
        return not thread.is_alive()

    # ---- القراءة والذاكرة ----

    def result_summary(self, team_id: str, result_chars: int = 600) -> dict:
        """ملخص قابل للعرض في المحادثة: حالة كل مهمة ونتيجتها والمراجعة."""
        team = self.board.team(team_id)
        tasks = []
        for task in team.get("tasks", []):
            result = ""
            try:
                sub = self.manager.get(task["id"])
                result = str(sub.get("result", "") or sub.get("error", ""))
            except Exception:
                result = "missing"
            tasks.append({
                "id": task["id"], "role": task["role"], "state": task["state"],
                "result": str(result)[:max(0, int(result_chars))],
            })
        return {
            "id": team["id"], "goal": team["goal"], "status": team["status"],
            "tasks": tasks, "review_output": team.get("review_output", ""),
            "note": team.get("note", ""),
        }

    def record_outcome(self, team_id: str) -> bool:
        """حفظ ملخص الفريق في الذاكرة العامة المشتركة — عبر الكائن المربوط فقط."""
        if self.memory is None:
            return False
        observe = getattr(self.memory, "observe", None)
        if not callable(observe):
            return False
        summary = self.result_summary(team_id, result_chars=300)
        lines = [f"فريق وكلاء: {summary['goal']} — الحالة: {summary['status']}"]
        if summary.get("review_output"):
            lines.append(f"المراجعة: {summary['review_output']}")
        for task in summary["tasks"]:
            if task["state"] == "completed":
                lines.append(f"[{task['role']}] {task['result']}")
        observe(str(sanitize_log_text("\n".join(lines)))[:MAX_MEMORY_CHARS], source="agent_team")
        return True

    # ---- تمريرات صريحة (بلا تكرار منطق اللوحة) ----

    def status(self, team_id: str) -> dict:
        return self.board.team(team_id)

    def list_teams(self, limit: int = 30) -> list:
        return self.board.list(limit)

    def active_teams(self) -> list:
        return self.board.active()

    def stop(self, team_id: str) -> dict:
        return self.board.stop(team_id)

    def roles(self) -> list:
        return sorted(AGENTS)


_RUNTIME: TeamRuntime | None = None
_RUNTIME_LOCK = threading.Lock()


def configure(**services) -> TeamRuntime:
    """ربط fail-closed: orchestrator مطلوب، والباقي اختياري بأسماء معروفة فقط.

    الاستخدام في main (سطر واحد بعد إنشاء AGENT_ORCHESTRATOR):
        from luna_team_runtime import configure
        TEAM_RUNTIME = configure(orchestrator=AGENT_ORCHESTRATOR, router=MODEL_ROUTER,
                                 allow_cloud_fn=_luna_allow_cloud, memory=MEMORY_PLUS)
    """
    global _RUNTIME
    unknown = [key for key in services if key not in _KNOWN_SERVICE_KEYS]
    if unknown:
        raise TypeError(f"luna_team_runtime configure: extra={sorted(unknown)}")
    missing = [key for key in _REQUIRED_SERVICE_KEYS if key not in services]
    if missing:
        raise TypeError(f"luna_team_runtime configure: missing={missing}")
    with _RUNTIME_LOCK:
        _RUNTIME = TeamRuntime(
            orchestrator=services["orchestrator"],
            router=services.get("router"),
            allow_cloud_fn=services.get("allow_cloud_fn"),
            memory=services.get("memory"),
            teams_path=services.get("teams_path"),
            tasks_path=services.get("tasks_path"),
            registry=services.get("registry"),
        )
        return _RUNTIME


def runtime() -> TeamRuntime | None:
    """الـRuntime الحي الوحيد (أو None قبل الإقلاع — لا بناء صامت)."""
    return _RUNTIME


def reset() -> None:
    """إزالة الربط — للاختبارات فقط؛ لا يلمس أي حالة محفوظة."""
    global _RUNTIME
    with _RUNTIME_LOCK:
        _RUNTIME = None


__all__ = [
    "TeamRuntime", "TeamRuntimeError", "configure", "runtime", "reset",
    "DEFAULT_MAX_WORKERS", "MAX_PLAN_TASKS",
]
