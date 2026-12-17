"""Catalog feature: LOKY-161 (فرق الوكلاء — Agent Teams).

Phase 4 of the capability closeout plan: teams of specialist agents on top of the
existing bounded structures — LunaSubagentManager (task lifecycle) and the single
Orchestrator (model calls). Nothing here spawns processes, shells, or autonomous
background execution: a team runs only after an explicit tool call, one bounded
dependency graph at a time, and no team is "completed" without a verifier review.

* SubagentProviderRegistry: يربط كل دور وكيل بمسار مزود/موديل مختلف عبر ModelRouter
  (purpose لكل دور) بحدود max_tokens صريحة — بلا موجّه ثانٍ ولا نسخ من المفاتيح.
* AgentTeamBoard: لوحة مهام مشتركة باعتماديات (DAG بالبناء)، رسائل بين الوكلاء،
  fork من تاريخ محادثة كسياق مقيد، إيقاف واكتشاف الوكلاء النشطين، ومراجعة إجبارية
  قبل إعلان الإنجاز.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from loky_agents import AGENTS
from loky_safety_net import sanitize_log_text


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TEAMS_PATH = PROJECT_ROOT / "data" / "state" / "agent_teams.json"
TEAM_STATES = {"draft", "running", "awaiting_review", "completed", "failed", "stopped"}
RUNNABLE_TEAM_STATES = {"draft", "stopped", "awaiting_review"}
MAX_TEAMS = 50
MAX_TEAM_TASKS = 12
MAX_GOAL_CHARS = 300
MAX_MESSAGE_CHARS = 2_000
MAX_MESSAGES_PER_TEAM = 100
MAX_REVIEW_CHARS = 4_000
MAX_REVIEW_RESULT_CHARS = 2_000
MAX_FORK_MESSAGES = 40
MAX_FORK_MESSAGE_CHARS = 800
VALID_FORK_ROLES = {"user", "assistant", "system"}
MIN_ROLE_WORKERS = 128
MAX_ROLE_TOKENS = 8_192


class AgentTeamError(ValueError):
    """A team request violates the bounded Agent Teams contract."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _team_id(value: Any) -> str:
    result = str(value or "").strip()
    if not re.fullmatch(r"team-[0-9a-f]{32}", result):
        raise AgentTeamError("معرّف الفريق غير صالح.")
    return result


class SubagentProviderRegistry:
    """مسار مزود/موديل لكل دور وكيل فوق ModelRouter الموجود — بلا موجّه ثانٍ.

    الدور غير المسجّل يعيد None فيسقط النداء على الـllm الافتراضي للمنسق؛
    التسجيل نفسه fail-closed: دور غير معروف أو محجوز (verifier) يُرفض.
    """

    def __init__(self, router: Any = None, allow_cloud_fn: Callable[[], bool] | None = None):
        self.router = router
        self._allow_cloud_fn = allow_cloud_fn
        self._roles: dict[str, dict[str, Any]] = {}

    def bind_router(self, router: Any, allow_cloud_fn: Callable[[], bool] | None = None) -> None:
        self.router = router
        if allow_cloud_fn is not None:
            self._allow_cloud_fn = allow_cloud_fn

    def register(self, role: str, purpose: str = "", max_tokens: int = 2048) -> dict[str, Any]:
        role = str(role or "").strip()
        if role not in AGENTS or role == "verifier":
            raise AgentTeamError("الدور غير معروف أو محجوز لوكيل التحقق.")
        purpose_text = str(purpose or "").strip() or f"agent_{role}"
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,40}", purpose_text):
            raise AgentTeamError("purpose غير صالح: حروف صغيرة وأرقام وشرطات سفلية فقط.")
        try:
            tokens = int(max_tokens)
        except (TypeError, ValueError, OverflowError):
            raise AgentTeamError("max_tokens يجب أن يكون عددًا صحيحًا.") from None
        row = {"purpose": purpose_text, "max_tokens": max(MIN_ROLE_WORKERS, min(tokens, MAX_ROLE_TOKENS))}
        self._roles[role] = row
        return dict(row)

    def llm_for(self, role: str) -> Callable[[list[dict], str], str] | None:
        spec = self._roles.get(str(role or "").strip())
        if spec is None or self.router is None:
            return None
        router = self.router
        purpose = spec["purpose"]
        max_tokens = spec["max_tokens"]
        allow_cloud_fn = self._allow_cloud_fn

        def llm(messages: list[dict], task_type: str) -> str:
            allow_cloud = bool(allow_cloud_fn()) if allow_cloud_fn is not None else True
            return router.complete(messages, temperature=0.7, max_tokens=max_tokens,
                                   purpose=purpose, allow_cloud=allow_cloud)

        return llm

    def status(self) -> dict[str, Any]:
        return {
            "roles": {role: dict(spec) for role, spec in sorted(self._roles.items())},
            "router": type(self.router).__name__ if self.router is not None else None,
        }


class AgentTeamBoard:
    """لوحة فرق مشتركة: اعتماديات DAG بالبناء + رسائل + fork + مراجعة قبل الإنجاز.

    مهام الفريق نفسها صفوف LunaSubagentManager الكاملة (دورة الحياة، التهذيب،
    الحدود، الاستئناف)؛ اللوحة تضيف التنسيق بينها فقط.
    """

    def __init__(self, manager: Any, teams_path: str | Path | None = None,
                 orchestrator: Any = None, max_teams: int = MAX_TEAMS,
                 bus: Any = None):
        self.manager = manager
        self.teams_path = Path(teams_path or DEFAULT_TEAMS_PATH).expanduser()
        self.orchestrator = orchestrator
        self.max_teams = max(10, min(int(max_teams), 200))
        # الناقل المركزي اختياري: عند حقنه تُبث حالة كل وكيل فرعي كأحداث
        # subagent.state تستهلكها لوحة المهام — ربط التوزيع بمسار العرض الحقيقي.
        self._bus = bus
        self._lock = threading.RLock()
        self._teams: list[dict[str, Any]] = self._load()

    def _publish(self, name: str, payload: dict[str, Any]) -> None:
        """بث حدث حالة وكيل عبر الناقل — تعطل الناقل لا يعطّل تشغيل الفريق."""
        if self._bus is None:
            return
        try:
            self._bus.publish(name, payload, source='agent_team_board')
        except Exception:
            pass

    def bind_orchestrator(self, orchestrator: Any) -> None:
        self.orchestrator = orchestrator

    def _load(self) -> list[dict[str, Any]]:
        try:
            if self.teams_path.is_symlink():
                return []
            if not self.teams_path.is_file() or self.teams_path.stat().st_size > 2 * 1024 * 1024:
                return []
            payload = json.loads(self.teams_path.read_text(encoding="utf-8"))
            rows = payload.get("teams", []) if isinstance(payload, dict) else []
            if not isinstance(rows, list):
                return []
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
            return []

        loaded: list[dict[str, Any]] = []
        changed = False
        for raw in rows[-self.max_teams:]:
            if not isinstance(raw, dict):
                changed = True
                continue
            try:
                team_id = _team_id(raw.get("id"))
                goal = str(sanitize_log_text(str(raw.get("goal", ""))))[:MAX_GOAL_CHARS]
                if not goal:
                    raise ValueError("invalid goal")
                status = str(raw.get("status", "draft"))
                if status not in TEAM_STATES:
                    raise ValueError("invalid status")
                tasks: list[dict[str, Any]] = []
                for entry in raw.get("tasks", []) if isinstance(raw.get("tasks"), list) else []:
                    if not isinstance(entry, dict):
                        raise ValueError("invalid task entry")
                    sub_id = str(entry.get("id", ""))
                    if not re.fullmatch(r"sub-[0-9a-f]{32}", sub_id):
                        raise ValueError("invalid sub id")
                    role = str(entry.get("role", "")).strip()
                    if role not in AGENTS:
                        raise ValueError("invalid role")
                    deps = []
                    for dep in entry.get("depends_on", []) if isinstance(entry.get("depends_on"), list) else []:
                        dep_id = str(dep)
                        if dep_id == sub_id or not re.fullmatch(r"sub-[0-9a-f]{32}", dep_id):
                            raise ValueError("invalid dependency")
                        deps.append(dep_id)
                    tasks.append({"id": sub_id, "role": role, "depends_on": deps,
                                  "skipped": bool(entry.get("skipped", False))})
                row = {
                    "id": team_id, "goal": goal, "status": status, "tasks": tasks,
                    "messages": self._load_messages(raw.get("messages")),
                    "review_output": str(sanitize_log_text(str(raw.get("review_output", ""))))[:MAX_REVIEW_CHARS],
                    "review_at": str(raw.get("review_at") or "")[:80],
                    "note": str(raw.get("note") or "")[:200],
                    "created_at": str(raw.get("created_at") or _now())[:80],
                    "updated_at": str(raw.get("updated_at") or _now())[:80],
                }
                if row["status"] == "running":
                    # الفريق ما كانش خلاص عند موت العملية؛ مهامه الفردية علّمها
                    # مدير المهام interrupted بالفعل — الفريق يتوقف بدل ما يكمل وهميًا.
                    row["status"] = "stopped"
                    row["note"] = "ProcessInterrupted"
                    row["updated_at"] = _now()
                    changed = True
                loaded.append(row)
            except (AgentTeamError, TypeError, ValueError):
                changed = True
        if changed:
            self._teams = loaded
            try:
                with self._lock:
                    self._save_locked()
            except OSError:
                pass
        return loaded

    @staticmethod
    def _load_messages(raw: Any) -> list[dict[str, Any]]:
        messages: list[dict[str, Any]] = []
        if not isinstance(raw, list):
            return messages
        for item in raw[-MAX_MESSAGES_PER_TEAM:]:
            if not isinstance(item, dict):
                continue
            text = str(sanitize_log_text(str(item.get("text", ""))))[:MAX_MESSAGE_CHARS]
            if not text:
                continue
            messages.append({
                "at": str(item.get("at") or "")[:80],
                "from": str(item.get("from") or "")[:48],
                "to": str(item.get("to") or "")[:48],
                "text": text,
            })
        return messages

    def _save_locked(self) -> None:
        self.teams_path.parent.mkdir(parents=True, exist_ok=True)
        if self.teams_path.is_symlink():
            raise OSError("Refusing to replace a symbolic-link team store.")
        fd, name = tempfile.mkstemp(
            prefix=".agent_teams_", suffix=".tmp", dir=str(self.teams_path.parent)
        )
        temp_path = Path(name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
                json.dump({"version": 1, "teams": self._teams}, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_path, self.teams_path)
            if os.name != "nt":
                try:
                    os.chmod(self.teams_path, 0o600)
                except OSError:
                    pass
        finally:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass

    def _find_locked(self, team_id: str) -> dict[str, Any]:
        key = _team_id(team_id)
        row = next((item for item in self._teams if item["id"] == key), None)
        if row is None:
            raise AgentTeamError("الفريق غير موجود.")
        return row

    def _prune_locked(self) -> None:
        while len(self._teams) > self.max_teams:
            index = next(
                (i for i, row in enumerate(self._teams)
                 if row["status"] in {"completed", "failed", "stopped"}),
                None,
            )
            if index is None:
                raise AgentTeamError("قائمة الفرق ممتلئة؛ لا يمكن حذف فريق نشط تلقائيًا.")
            self._teams.pop(index)

    @staticmethod
    def _summary(row: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": row["id"], "goal": row["goal"], "status": row["status"],
            "tasks": len(row["tasks"]),
            "messages": len(row["messages"]),
            "reviewed": bool(row["review_output"]),
            "review_at": row["review_at"], "note": row["note"],
            "created_at": row["created_at"], "updated_at": row["updated_at"],
        }

    def create_team(self, goal: str) -> dict[str, Any]:
        goal_text = str(sanitize_log_text(str(goal or ""))).strip()[:MAX_GOAL_CHARS]
        if not goal_text:
            raise AgentTeamError("اكتب هدف فريق من 1 إلى 300 حرف.")
        now = _now()
        row = {
            "id": "team-" + uuid.uuid4().hex, "goal": goal_text, "status": "draft",
            "tasks": [], "messages": [], "review_output": "", "review_at": "",
            "note": "", "created_at": now, "updated_at": now,
        }
        with self._lock:
            previous = list(self._teams)
            self._teams.append(row)
            try:
                self._prune_locked()
                self._save_locked()
            except Exception:
                self._teams = previous
                raise
        return self._summary(row)

    def add_task(self, team_id: str, role: str, task: str, context: str = "",
                 depends_on: list[str] | None = None,
                 fork_history: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        with self._lock:
            team = self._find_locked(team_id)
            if team["status"] not in {"draft", "stopped"}:
                raise AgentTeamError("لا يمكن إضافة مهام إلا لفريق في حالة draft أو stopped.")
            if len(team["tasks"]) >= MAX_TEAM_TASKS:
                raise AgentTeamError(f"الحد الأقصى {MAX_TEAM_TASKS} مهمة لكل فريق.")
            known_ids = {entry["id"] for entry in team["tasks"]}
            deps: list[str] = []
            for dep in depends_on or []:
                dep_id = str(dep or "").strip()
                if dep_id not in known_ids:
                    raise AgentTeamError("الاعتمادية يجب أن تشير لمهمة موجودة مسبقًا في نفس الفريق.")
                if dep_id not in deps:
                    deps.append(dep_id)
            fork_context = self._fork_context(fork_history)
            effective_context = "\n".join(part for part in (str(context or ""), fork_context) if part)
            created = self.manager.create(role, task, effective_context)
            entry = {"id": created["id"], "role": created["role"],
                     "depends_on": deps, "skipped": False}
            team["tasks"].append(entry)
            team["updated_at"] = _now()
            try:
                self._save_locked()
            except Exception:
                team["tasks"].pop()
                raise
            return dict(entry)

    @staticmethod
    def _fork_context(fork_history: list[dict[str, Any]] | None) -> str:
        """تحويل تاريخ محادثة مقيد لسياق مهمة — مهذب ومقصوص قبل أي تخزين."""
        if not fork_history:
            return ""
        if not isinstance(fork_history, list) or len(fork_history) > MAX_FORK_MESSAGES:
            raise AgentTeamError(f"تاريخ المحادثة يجب أن يكون قائمة بحد أقصى {MAX_FORK_MESSAGES} رسالة.")
        lines: list[str] = []
        for item in fork_history:
            if not isinstance(item, dict):
                raise AgentTeamError("كل عنصر في تاريخ المحادثة يجب أن يكون {role, content}.")
            role = str(item.get("role", "")).strip().lower()
            if role not in VALID_FORK_ROLES:
                raise AgentTeamError("أدوار fork المسموحة: user وassistant وsystem فقط.")
            content = str(sanitize_log_text(str(item.get("content", "")))).strip()[:MAX_FORK_MESSAGE_CHARS]
            if content:
                lines.append(f"{role}: {content}")
        return "\n".join(lines)

    def post_message(self, team_id: str, from_role: str, to_task_id: str, text: str) -> dict[str, Any]:
        sender = str(from_role or "").strip()
        if sender != "luna" and sender not in AGENTS:
            raise AgentTeamError("المرسل يجب أن يكون 'luna' أو دور وكيل معروف.")
        message_text = str(sanitize_log_text(str(text or ""))).strip()[:MAX_MESSAGE_CHARS]
        if not message_text:
            raise AgentTeamError("الرسالة فارغة.")
        with self._lock:
            team = self._find_locked(team_id)
            recipient = str(to_task_id or "").strip()
            if recipient not in {entry["id"] for entry in team["tasks"]}:
                raise AgentTeamError("مستلم الرسالة يجب أن يكون مهمة موجودة في نفس الفريق.")
            message = {"at": _now(), "from": sender[:48], "to": recipient[:48], "text": message_text}
            team["messages"].append(message)
            if len(team["messages"]) > MAX_MESSAGES_PER_TEAM:
                del team["messages"][: len(team["messages"]) - MAX_MESSAGES_PER_TEAM]
            team["updated_at"] = _now()
            try:
                self._save_locked()
            except Exception:
                team["messages"].pop()
                raise
            return dict(message)

    def messages_for(self, team_id: str, to_task_id: str = "") -> list[dict[str, Any]]:
        with self._lock:
            team = self._find_locked(team_id)
            rows = [dict(m) for m in team["messages"]
                    if not to_task_id or m["to"] == str(to_task_id).strip()]
        return rows

    def _sub_status(self, sub_id: str) -> str:
        try:
            return str(self.manager.get(sub_id).get("status", "missing"))
        except Exception:
            return "missing"

    def _live_tasks_locked(self, team: dict[str, Any]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for entry in team["tasks"]:
            state = "skipped" if entry["skipped"] else self._sub_status(entry["id"])
            rows.append({"id": entry["id"], "role": entry["role"],
                         "depends_on": list(entry["depends_on"]), "state": state})
        return rows

    def _ready_entries(self, team: dict[str, Any]) -> list[dict[str, Any]]:
        states = {entry["id"]: self._sub_status(entry["id"]) for entry in team["tasks"]}
        ready: list[dict[str, Any]] = []
        for entry in team["tasks"]:
            if entry["skipped"] or states.get(entry["id"]) != "queued":
                continue
            if all(states.get(dep) == "completed" for dep in entry["depends_on"]):
                ready.append(entry)
        return ready

    def _skip_dependents_locked(self, team: dict[str, Any], failed_ids: set[str]) -> int:
        changed = 0
        changed_something = True
        while changed_something:
            changed_something = False
            for entry in team["tasks"]:
                if entry["skipped"]:
                    continue
                if any(dep in failed_ids for dep in entry["depends_on"]):
                    entry["skipped"] = True
                    failed_ids.add(entry["id"])
                    changed += 1
                    changed_something = True
        return changed

    def run_team(self, team_id: str, max_workers: int = 2) -> dict[str, Any]:
        with self._lock:
            team = self._find_locked(team_id)
            if team["status"] == "running":
                raise AgentTeamError("الفريق يعمل بالفعل.")
            if team["status"] not in RUNNABLE_TEAM_STATES:
                raise AgentTeamError("الفريق ليس في حالة تسمح بالتشغيل.")
            if not team["tasks"]:
                raise AgentTeamError("لا توجد مهام في الفريق.")
            runnable = any(
                not entry["skipped"] and self._sub_status(entry["id"]) in {"queued", "failed", "interrupted"}
                for entry in team["tasks"]
            )
            if not runnable:
                raise AgentTeamError("لا توجد مهام قابلة للتشغيل أو الاستئناف في الفريق.")
            team["status"] = "running"
            team["updated_at"] = _now()
            try:
                self._save_locked()
            except Exception:
                team["status"] = "draft"
                raise
            team_tasks = [dict(entry) for entry in team["tasks"]]

        try:
            workers = max(1, min(int(max_workers), 3, max(1, len(team_tasks))))
            while True:
                with self._lock:
                    team = self._find_locked(team_id)
                    if team["status"] != "running":
                        break
                    ready = self._ready_entries(team)
                if not ready:
                    break
                if workers <= 1 or len(ready) == 1:
                    for entry in ready:
                        self._run_entry(entry["id"])
                else:
                    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="luna-team") as pool:
                        futures = {pool.submit(self._run_entry, entry["id"]): entry["id"] for entry in ready}
                        for future in as_completed(futures):
                            future.result()
        except Exception:
            with self._lock:
                team = self._find_locked(team_id)
                if team["status"] == "running":
                    team["status"] = "stopped"
                    team["updated_at"] = _now()
                    try:
                        self._save_locked()
                    except OSError:
                        pass
            raise

        return self.finalize_team(team_id)

    def _run_entry(self, sub_id: str) -> dict[str, Any]:
        """تشغيل وكيل واحد مع بث حالته ونتيجته وخطئه — لا ابتلاع صامت للأخطاء."""
        self._publish('subagent.state', {'task_id': sub_id, 'state': 'running'})
        try:
            result = self.manager.run(sub_id)
        except Exception as exc:
            # نوع الاستثناء فقط — الرسائل قد تحمل محتوى المستخدم.
            error = type(exc).__name__[:80]
            self._publish('subagent.state',
                          {'task_id': sub_id, 'state': 'failed', 'error': error})
            return {'id': sub_id, 'status': 'failed', 'error': error}
        state = str(result.get('status', 'failed')) if isinstance(result, dict) else 'failed'
        error = str(result.get('error', ''))[:80] if isinstance(result, dict) else ''
        payload: dict[str, Any] = {'task_id': sub_id, 'state': state}
        if error:
            payload['error'] = error
        self._publish('subagent.state', payload)
        return result if isinstance(result, dict) else {'id': sub_id, 'status': state}

    def finalize_team(self, team_id: str) -> dict[str, Any]:
        """يقفل حالة الفريق بعد اكتمال الجولات: إنجاز بمراجعة، فشل، أو توقف."""
        with self._lock:
            team = self._find_locked(team_id)
            if team["status"] != "running":
                # إيقاف صريح من المستخدم أثناء التشغيل لا تُعاد كتابته هنا.
                return self.team(team_id)
            live = self._live_tasks_locked(team)
            states = [item["state"] for item in live]
            failed_ids = {item["id"] for item in live if item["state"] in {"failed", "missing"}}
            skipped = self._skip_dependents_locked(team, failed_ids)
            live = self._live_tasks_locked(team)
            states = [item["state"] for item in live]
            if all(state == "completed" for state in states):
                team["status"] = "awaiting_review"
            elif any(state == "failed" for state in states):
                team["status"] = "failed"
            else:
                team["status"] = "stopped"
            team["updated_at"] = _now()
            try:
                self._save_locked()
            except Exception:
                pass
        if team["status"] == "awaiting_review":
            return self.review_team(team_id)
        return self.team(team_id)

    def review_team(self, team_id: str) -> dict[str, Any]:
        """مراجعة إجبارية قبل إعلان الإنجاز: بلا مراجعة verifier لا تكتمل حالة الفريق."""
        with self._lock:
            team = self._find_locked(team_id)
            if team["status"] != "awaiting_review":
                raise AgentTeamError("المراجعة متاحة فقط للفريق المنتظر المراجعة.")
            orchestrator = self.orchestrator or getattr(self.manager, "orchestrator", None)
            if orchestrator is None:
                raise AgentTeamError("منسق الوكلاء غير متصل.")
            listing = []
            for entry in team["tasks"]:
                try:
                    sub = self.manager.get(entry["id"])
                except Exception:
                    continue
                listing.append(f"### {entry['role']} ({entry['id']})\n{str(sub.get('result', ''))[:MAX_REVIEW_RESULT_CHARS]}")
            prompt = (f"هدف الفريق:\n{team['goal']}\n\nنتائج الوكلاء:\n"
                      + "\n\n".join(listing)
                      + "\n\nراجع النتائج: اكتب التناقضات والادعاءات من غير دليل، أو اكتب \"سليمة\" إذا كانت النتائج متسقة ومؤكدة.")
            try:
                review = str(sanitize_log_text(str(orchestrator.run_agent("verifier", prompt, "")))).strip()
            except Exception as exc:
                team["note"] = f"ReviewFailed:{type(exc).__name__}"[:200]
                team["updated_at"] = _now()
                try:
                    self._save_locked()
                except OSError:
                    pass
                return self.team(team_id)
            if not review:
                review = "EmptyResponse"
            team["review_output"] = review[:MAX_REVIEW_CHARS]
            team["review_at"] = _now()
            team["status"] = "completed"
            team["updated_at"] = team["review_at"]
            try:
                self._save_locked()
            except Exception:
                pass
            return self.team(team_id)

    def stop(self, team_id: str) -> dict[str, Any]:
        with self._lock:
            team = self._find_locked(team_id)
            if team["status"] in {"completed", "failed"}:
                raise AgentTeamError("الفريق منتهٍ بالفعل؛ لا شيء لإيقافه.")
        cancelled = 0
        with self._lock:
            for entry in team["tasks"]:
                if self._sub_status(entry["id"]) == "queued":
                    try:
                        result = self.manager.cancel(entry["id"])
                        if result.get("cancelled"):
                            cancelled += 1
                    except Exception:
                        continue
            team["status"] = "stopped"
            team["note"] = f"StoppedByUser:{cancelled}"[:200]
            team["updated_at"] = _now()
            try:
                self._save_locked()
            except Exception:
                pass
            return {**self._summary(team), "cancelled_tasks": cancelled}

    def team(self, team_id: str) -> dict[str, Any]:
        with self._lock:
            row = self._find_locked(team_id)
            detail = {
                "id": row["id"], "goal": row["goal"], "status": row["status"],
                "tasks": self._live_tasks_locked(row),
                "messages": [dict(m) for m in row["messages"][-MAX_MESSAGES_PER_TEAM:]],
                "review_output": row["review_output"], "review_at": row["review_at"],
                "note": row["note"], "created_at": row["created_at"], "updated_at": row["updated_at"],
            }
        return detail

    def list(self, limit: int = 30) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 100))
        with self._lock:
            rows = [self._summary(row) for row in self._teams[-limit:]]
        return list(reversed(rows))

    def active(self) -> list[dict[str, Any]]:
        """اكتشاف الفرق النشطة والوكلاء المشغولين فيها الآن."""
        with self._lock:
            rows = [row for row in self._teams if row["status"] in {"running", "awaiting_review"}]
            out = []
            for row in rows:
                busy = [entry["id"] for entry in row["tasks"] if self._sub_status(entry["id"]) == "running"]
                out.append({**self._summary(row), "running_subtasks": busy})
        return out


__all__ = ["AgentTeamBoard", "AgentTeamError", "SubagentProviderRegistry",
           "TEAM_STATES", "MAX_TEAM_TASKS", "MAX_FORK_MESSAGES"]
