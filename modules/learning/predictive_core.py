"""Predictive Core — تنبيه استباقي محلي فوق أنظمة القياس القائمة.

يقرأ فقط من AgentTaskLifecycle وErrorLog، ويحوّل المؤشرات المتكررة
إلى اكتشافات مع اقتراح صريح، مع خيار رفع تذكير عبر ProactiveEngine.
لا ينفذ أي إجراء تلقائيًا: كل اقتراح ينتظر قرار المستخدم.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCAN_EVENT_LIMIT = 120
ERROR_TAIL_LIMIT = 60
FAIL_REPEAT_THRESHOLD = 3
ERROR_REPEAT_THRESHOLD = 4
BLOCKED_AFTER = timedelta(hours=6)
REMINDER_COOLDOWN = timedelta(hours=24)
REMINDER_LEAD = timedelta(hours=1)
STATE_VERSION = 1

_COMPONENT_RE = re.compile(r"^\[[^\]]+\]\s*\[([^\]]+)\]")
_STATE_PATH_MAX = 4096


class PredictiveCore:
    """تحليل إشارات من الأنظمة القائمة وإنتاج اكتشافات قابلة للمراجعة."""

    def __init__(
        self,
        task_lifecycle: Any = None,
        error_log: Any = None,
        state_path: str | os.PathLike[str] | None = None,
    ) -> None:
        self._lifecycle = task_lifecycle
        self._error_log = error_log
        self._state_path: Path | None = None
        if state_path is not None:
            raw = Path(str(state_path))
            if len(raw.parts) <= _STATE_PATH_MAX and ".." not in raw.parts:
                self._state_path = raw

    def _load_state(self) -> dict[str, Any]:
        if self._state_path is None:
            return {"version": STATE_VERSION, "raised": {}}
        try:
            data = json.loads(self._state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"version": STATE_VERSION, "raised": {}}
        if not isinstance(data, dict):
            return {"version": STATE_VERSION, "raised": {}}
        raised = data.get("raised")
        if not isinstance(raised, dict):
            raised = {}
        return {"version": STATE_VERSION, "raised": raised}

    def _save_state(self, state: dict[str, Any]) -> None:
        if self._state_path is None:
            return
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(
                dir=str(self._state_path.parent), prefix=".predictive-", suffix=".json"
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(state, stream, ensure_ascii=False, indent=1)
                os.replace(tmp_name, self._state_path)
            except BaseException:
                try:
                    Path(tmp_name).unlink(missing_ok=True)
                except OSError:
                    pass
                raise
        except OSError:
            pass

    def scan(self, now: datetime | None = None) -> list[dict[str, Any]]:
        moment = now or datetime.now(timezone.utc)
        findings: list[dict[str, Any]] = []
        seen: set[str] = set()

        findings.extend(self._scan_task_failures())
        findings.extend(self._scan_blocked_tasks(moment))
        findings.extend(self._scan_error_log())
        for item in findings:
            key = str(item.get("key", ""))
            if key and key not in seen:
                seen.add(key)
            else:
                item["duplicate"] = True
        return [item for item in findings if not item.pop("duplicate", False)]

    def _scan_task_failures(self) -> list[dict[str, Any]]:
        if self._lifecycle is None:
            return []
        try:
            events = self._lifecycle.events(limit=SCAN_EVENT_LIMIT)
        except Exception:
            return []
        fails: dict[str, int] = {}
        for event in events:
            state = event.get("state") or {}
            if isinstance(state, dict) and state.get("phase") == "failed":
                mode = str(state.get("mode", "other"))[:40]
                fails[mode] = fails.get(mode, 0) + 1
        findings = []
        for mode, count in sorted(fails.items()):
            if count >= FAIL_REPEAT_THRESHOLD:
                findings.append({
                    "key": f"task-fails:{mode}",
                    "severity": "warning",
                    "title": f"تكرار فشل مهام ({mode})",
                    "detail": f"فشلت {count} مهام من نوع {mode} في آخر الأحداث المسجلة.",
                    "suggestion": f"راجع أخطاء مهام {mode} الأخيرة قبل إطلاق مهام جديدة من نفس النوع.",
                })
        return findings

    def _scan_blocked_tasks(self, moment: datetime) -> list[dict[str, Any]]:
        if self._lifecycle is None:
            return []
        try:
            events = self._lifecycle.events(limit=SCAN_EVENT_LIMIT)
        except Exception:
            return []
        latest: dict[int, dict[str, Any]] = {}
        for event in events:
            try:
                latest[int(event.get("task_id", 0))] = event
            except (TypeError, ValueError):
                continue
        findings = []
        for task_id, event in sorted(latest.items()):
            state = event.get("state") or {}
            if not isinstance(state, dict) or state.get("phase") != "blocked":
                continue
            blocked_since = self._parse_time(event.get("occurred_at"))
            if blocked_since is None or moment - blocked_since < BLOCKED_AFTER:
                continue
            findings.append({
                "key": f"blocked:{task_id}",
                "severity": "warning",
                "title": f"مهمة محجوبة طويلًا (#{task_id})",
                "detail": "المهمة في حالة blocked لأكثر من ست ساعات دون تغيير.",
                "suggestion": f"راجع المهمة رقم {task_id}: إما الموافقة على ما تنتظره أو إلغاؤها.",
            })
        return findings

    def _scan_error_log(self) -> list[dict[str, Any]]:
        if self._error_log is None:
            return []
        try:
            text = self._error_log.tail(ERROR_TAIL_LIMIT)
        except Exception:
            return []
        if "سجل الأخطاء فارغ" in text:
            return []
        counts: dict[str, int] = {}
        for line in text.splitlines():
            match = _COMPONENT_RE.match(line.strip())
            if match:
                component = match.group(1).strip()[:60]
                counts[component] = counts.get(component, 0) + 1
        findings = []
        for component, count in sorted(counts.items()):
            if count >= ERROR_REPEAT_THRESHOLD:
                findings.append({
                    "key": f"errors:{component}",
                    "severity": "info",
                    "title": f"أخطاء متكررة من ({component})",
                    "detail": f"ظهر {count} خطأ من المكوّن نفسه في آخر السجل.",
                    "suggestion": f"افحص أخطاء المكوّن {component}؛ التكرار المؤشر المبكر لمشكلة أثقل.",
                })
        return findings

    @staticmethod
    def _parse_time(value: Any) -> datetime | None:
        try:
            parsed = datetime.fromisoformat(str(value))
        except (TypeError, ValueError):
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed

    def raise_reminders(
        self,
        findings: list[dict[str, Any]],
        engine: Any,
        target_session_id: str | None = None,
        now: datetime | None = None,
    ) -> list[str]:
        """يرفع تذكيرًا واحدًا لكل اكتشاف جديد، بمعدل مرة كل 24 ساعة كحد أقصى."""
        moment = now or datetime.now(timezone.utc)
        state = self._load_state()
        raised: dict[str, str] = dict(state.get("raised", {}))
        created: list[str] = []
        for item in findings:
            key = str(item.get("key", "")).strip()
            if not key:
                continue
            last = self._parse_time(raised.get(key))
            if last is not None and moment - last < REMINDER_COOLDOWN:
                continue
            message = str(item.get("suggestion") or item.get("title") or "").strip()[:500]
            if not message:
                continue
            due = (moment + REMINDER_LEAD).astimezone().replace(microsecond=0)
            try:
                engine.add_reminder(
                    f"[توقع استباقي] {message}",
                    due,
                    target_session_id=target_session_id,
                )
            except Exception:
                continue
            raised[key] = moment.isoformat()
            created.append(key)
        if created:
            state["raised"] = raised
            self._save_state(state)
        return created

    def status(self) -> dict[str, Any]:
        findings = self.scan()
        return {
            "signals": len(findings),
            "keys": [str(item.get("key")) for item in findings],
        }
