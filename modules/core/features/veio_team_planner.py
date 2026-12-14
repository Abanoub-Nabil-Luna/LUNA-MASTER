# -*- coding: utf-8 -*-
"""مخطط فرق الوكلاء (المرحلة 2): هدف المستخدم → فريق مهام فرعية بأدوار واعتماديات.

الفجوة (أمر التنفيذ — المرحلة 2): AgentTeamBoard كامل (DAG بالبناء، رسائل،
مراجعة verifier إجبارية، إيقاف/استئناف) لكنه غير موصول بمسار المستخدم — لا يوجد
من طلب المستخدم إلى فريق. هذه الوحدة هي الحلقة الناقصة فوق اللوحة الموجودة
**بلا إنشاء منسق ثانٍ ولا ذاكرة ثانية**:

- التخطيط عبر منسق الوكلاء الحالي نفسه (Orchestrator) بمخرجات JSON محصّنة،
  مع سقوط حتمي صادق لخطة مبسطة حين لا يوجد نموذج أو تكون المخرجات تالفة.
- الأدوار من سجل الأدوار الموجود فقط (loky_agents.AGENTS) — verifier محجوز
  للمراجعة الآلية في اللوحة ولا يُسند كمهمة، وأي دور غريب يُرفض (fail-closed).
- الاعتماديات بمؤشرات صارمة: كل مهمة تعتمد على مهام سابقة لها فقط — الـDAG
  يبقى بالبناء كما تفرضه AgentTeamBoard.add_task.
- سياق المحادثة النشطة يدخل مهام الفريق عبر fork_history المحكوم في اللوحة
  (تهذيب وقص داخل AgentTeamBoard نفسه) — لا نسخة موازية للسياق.
"""
from __future__ import annotations

import json
import re
from typing import Any

try:  # نفس سجل الأدوار الموجود — بلا ازدواج ولا أدوار جديدة من هذه الوحدة.
    from loky_agents import AGENTS
except ImportError:  # سياق الحزم
    from modules.core.agents.loky_agents import AGENTS


RESERVED_ROLES = frozenset({"verifier"})
MAX_PLAN_TASKS = 5
MAX_TASK_TEXT = 800
MAX_GOAL_TEXT = 300
MAX_HISTORY_MESSAGES = 6
MAX_HISTORY_CHARS = 500

_VALID_ROLES = frozenset(AGENTS) - RESERVED_ROLES

_PLAN_SYSTEM = (
    "أنت مخطط فرق وكلاء داخل VEIO/LUNA. أخرج JSON فقط بالشكل "
    '{"tasks":[{"role":"...","task":"...","depends_on":[0]}]}. '
    "قسّم هدف المستخدم إلى مهام فرعية مستقلة قدر الإمكان: لكل مهمة دور واحد "
    "من الأدوار المسموحة ووصف مهمة محدد النطاق، والاعتماديات بمؤشرات المهام "
    "السابقة فقط عندما تكون المهمة تحتاج نتائجها. حتى خمس مهام. "
    "لا تعيّن دور verifier؛ المراجعة تتم آليًا بعد انتهاء الفريق. "
    "لا تخترع أدوارًا خارج القائمة ولا تكرر نفس المهمة لعدة أدوار بلا سبب."
)


class TeamPlannerError(RuntimeError):
    """فشل التخطيط أو الإنشاء — الرسالة آمنة للعرض ولا تحمل بيانات الطلب."""


def _clip(text: str, limit: int) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


class TeamPlanner:
    """يحوّل هدفًا واحدًا إلى فريق على AgentTeamBoard الموجود — ولا يشغّل شيئًا بنفسه."""

    def __init__(self, board: Any, orchestrator: Any = None):
        self.board = board
        self.orchestrator = orchestrator
        if self.orchestrator is None:
            self.orchestrator = getattr(board, "orchestrator", None)

    # --------------------------------------------------------------- التخطيط
    def plan(self, goal: str, history: list[dict] | None = None) -> dict[str, Any]:
        """أنشئ فريقًا من الهدف: مهام بأدوار صالحة واعتماديات DAG — ثم أعِد تفاصيله."""
        goal_text = _clip(goal, MAX_GOAL_TEXT)
        if not goal_text:
            raise TeamPlannerError("اكتب هدف الفريق أولًا.")
        team = self.board.create_team(goal_text)
        try:
            planned = self._plan_tasks(goal_text, history or [])
            if not planned:
                planned = self._fallback_plan(goal_text)
            created_ids: list[str] = []
            for index, item in enumerate(planned[:MAX_PLAN_TASKS]):
                depends_on = [created_ids[dep] for dep in item["depends_on"] if dep < index]
                entry = self.board.add_task(
                    team["id"], item["role"], item["task"],
                    context=item["context"], depends_on=depends_on,
                    fork_history=history or None,
                )
                created_ids.append(entry["id"])
        except Exception:
            # فريق بلا مهام لا يُترك معلقًا في الواجهة — يُوقف ويُعرض سبب فشل التخطيط.
            try:
                self.board.stop(team["id"])
            except Exception:
                pass
            raise
        return self.board.team(team["id"])

    def _plan_tasks(self, goal: str, history: list[dict]) -> list[dict[str, str]]:
        """خطة عبر منسق الوكلاء الحالي — مخرجات تالفة أو أدوار غريبة تُسقط بأمان."""
        if self.orchestrator is None or getattr(self.orchestrator, "llm", None) is None:
            return []
        user = (f"الهدف:\n{goal}\n\nالأدوار المسموحة: "
                + "، ".join(sorted(_VALID_ROLES)) + "\n")
        if history:
            lines = [
                f"{item.get('role', '')}: {_clip(item.get('content', ''), MAX_HISTORY_CHARS)}"
                for item in history[-MAX_HISTORY_MESSAGES:]
                if _clip(item.get("content", ""), 10**6)
            ]
            if lines:
                user += "سياق المحادثة الحالية (مرجع فقط):\n" + "\n".join(lines) + "\n"
        raw = self._ask_plan_json(user)
        return self._parse_plan(raw)

    def _ask_plan_json(self, user: str) -> str:
        system = _PLAN_SYSTEM
        try:
            llm = getattr(self.orchestrator, "llm", None)
            if llm is None:
                return ""
            raw = llm([{"role": "system", "content": system},
                       {"role": "user", "content": user}], "reasoning") or ""
            return str(raw)
        except Exception:
            return ""

    @staticmethod
    def _parse_plan(raw: str) -> list[dict[str, Any]]:
        first, last = raw.find("{"), raw.rfind("}")
        if first < 0 or last <= first:
            return []
        try:
            parsed = json.loads(raw[first:last + 1])
        except (json.JSONDecodeError, ValueError):
            return []
        rows = parsed.get("tasks") if isinstance(parsed, dict) else None
        if not isinstance(rows, list):
            return []
        out: list[dict[str, Any]] = []
        for index, item in enumerate(rows):
            if not isinstance(item, dict) or index >= MAX_PLAN_TASKS:
                break
            role = str(item.get("role", "")).strip()
            task = _clip(item.get("task", ""), MAX_TASK_TEXT)
            if role not in _VALID_ROLES or len(task) < 5:
                continue
            raw_deps = item.get("depends_on")
            deps = sorted({
                int(dep) for dep in (raw_deps if isinstance(raw_deps, list) else [])
                if isinstance(dep, (int, float)) and 0 <= int(dep) < index
            })
            out.append({"role": role, "task": task,
                        "depends_on": deps[:index], "context": ""})
        return out

    @staticmethod
    def _fallback_plan(goal: str) -> list[dict[str, str]]:
        """سقوط حتمي صادق بلا نموذج: جمع أدلة ثم خطة تنفيذ — بلا ادعاء ذكاء غير موجود."""
        return [
            {"role": "researcher",
             "task": f"اجمع المتطلبات والأدلة اللازمة للهدف التالي، وحدد النواقص: {goal}",
             "depends_on": [], "context": ""},
            {"role": "planner",
             "task": f"حوّل نتائج جمع المتطلبات إلى خطة تنفيذ مرتبة بالاعتماديات للهدف: {goal}",
             "depends_on": [0], "context": ""},
        ]

    # --------------------------------------------------------------- عرض الحالة
    def status_lines(self, team_id: str) -> str:
        """سطر حالة مقروء للواجهة: حالة الفريق + كل مهمة بدورها وحالتها."""
        try:
            team = self.board.team(team_id)
        except Exception as exc:
            raise TeamPlannerError(type(exc).__name__) from None
        state_labels = {
            "queued": "في الانتظار", "running": "تعمل الآن", "completed": "أكتملت",
            "failed": "فشلت", "cancelled": "أُلغيت", "interrupted": "انقطعت",
            "skipped": "تخطّت لفشل اعتمادية",
        }
        status_labels = {
            "draft": "مسودة", "running": "تعمل الآن", "awaiting_review": "تنتظر المراجعة",
            "completed": "أكتملت بمراجعة", "failed": "فشلت", "stopped": "متوقفة",
        }
        lines = [
            f"فريق {team['id'][:16]}… — الحالة: {status_labels.get(team['status'], team['status'])}",
            f"الهدف: {team['goal']}",
        ]
        for entry in team["tasks"]:
            label = state_labels.get(entry["state"], entry["state"])
            deps = f" (يعتمد على {len(entry['depends_on'])} مهمة)" if entry["depends_on"] else ""
            lines.append(f"- [{entry['role']}] {label}{deps} — {entry['id'][:16]}…")
        if team["review_output"]:
            preview = _clip(team["review_output"], 400)
            lines.append(f"مراجعة المدقق: {preview}")
        if team["note"]:
            lines.append(f"ملاحظة: {team['note']}")
        return "\n".join(lines)

    def recent_teams_text(self, limit: int = 5) -> str:
        """ملخص آخر الفرق لواجهة الوكلاء — فارغ بصدق إن لم توجد فرق."""
        rows = self.board.list(limit=limit) if self.board is not None else []
        if not rows:
            return "لا توجد فرق سابقة بعد."
        labels = {
            "draft": "مسودة", "running": "تعمل", "awaiting_review": "تنتظر مراجعة",
            "completed": "أكتملت", "failed": "فشلت", "stopped": "متوقفة",
        }
        return "\n".join(
            f"- {row['id'][:16]}… — {labels.get(row['status'], row['status'])} — "
            f"{row['tasks']} مهام — {row['goal'][:80]}"
            for row in rows
        )


__all__ = ["TeamPlanner", "TeamPlannerError", "MAX_PLAN_TASKS", "RESERVED_ROLES"]
