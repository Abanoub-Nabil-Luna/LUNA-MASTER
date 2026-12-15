# -*- coding: utf-8 -*-
"""حياة OS (النظام 31): أهداف وروتين يومي فوق الذاكرة اليومية (22).

قرار بناء موثق (2026-12-15): تنفيذ صغير قابل للاختبار فوق
DailyAdaptiveMemory المحقونة من digital_second_brain — بلا ذاكرة مستقلة
وبلا أي خدمة سحابية. التخزين JSON محلي بكتابة ذرية، والتقارير صادقة:
ما لا يوجد يُقال إنه لا يوجد.
"""
from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

from modules.foundation.path_safety import has_reparse_component, path_lock
from typing import Any, Callable

FEATURE_ID = "LOKY-031"
_MAX_GOALS = 500
_MAX_ROUTINES = 500
_MAX_CHECK_DAYS = 5000
_MAX_STORE_BYTES = 2 * 1024 * 1024


class LifeOSError(ValueError):
    """خطأ إدخال في هدف أو روتين."""


def _today() -> date:
    return date.today()


def _safe_text(value: str, limit: int = 200) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise LifeOSError("النص مطلوب ولا يمكن أن يكون فارغًا")
    if len(text) > limit:
        raise LifeOSError(f"النص لا يتجاوز {limit} حرفًا")
    return text


def _parse_day(value: str | None) -> str | None:
    if value is None:
        return None
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date().isoformat()
    except ValueError as exc:
        raise LifeOSError("صيغة التاريخ يجب أن تكون YYYY-MM-DD") from exc


class LifeOS:
    """أهداف وروتين يومي بملخص صادق — يقوم فوق الذاكرة اليومية المحقونة."""

    def __init__(
        self,
        project_dir: str | Path,
        *,
        memory: Any = None,
        clock: Callable[[], date] | None = None,
    ):
        self._dir = Path(project_dir)
        self._path = self._dir / "life_os.json"
        if has_reparse_component(self._path):
            raise LifeOSError("مسار حياة OS يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._dir.mkdir(parents=True, exist_ok=True)
        if has_reparse_component(self._path):
            raise LifeOSError("مسار حياة OS يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._lock = path_lock(self._path)
        self._memory = memory
        self._clock = clock or _today
        self._goals: list[dict[str, Any]] = []
        self._routines: list[dict[str, Any]] = []
        self._checks: dict[str, list[str]] = {}
        self._load()

    def _load(self) -> None:
        if has_reparse_component(self._path):
            raise LifeOSError("مسار حياة OS يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        if not self._path.exists():
            return
        if self._path.stat().st_size > _MAX_STORE_BYTES:
            raise LifeOSError("ملف حياة OS تجاوز الحد الآمن.")
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise LifeOSError("ملف حياة OS تالف؛ لم يتم استبداله تلقائيًا.") from exc
        if not isinstance(loaded, dict):
            raise LifeOSError("بنية ملف حياة OS غير صالحة.")
        raw_goals = loaded.get("goals", [])
        raw_routines = loaded.get("routines", [])
        raw_checks = loaded.get("checks", {})
        if (
            not isinstance(raw_goals, list) or len(raw_goals) > _MAX_GOALS
            or not isinstance(raw_routines, list) or len(raw_routines) > _MAX_ROUTINES
            or not isinstance(raw_checks, dict) or len(raw_checks) > _MAX_CHECK_DAYS
        ):
            raise LifeOSError("بنية أو حجم بيانات حياة OS غير صالح.")
        goals = []
        goal_ids = set()
        for goal in raw_goals:
            if not isinstance(goal, dict):
                raise LifeOSError("يحتوي سجل الأهداف على عنصر غير صالح.")
            try:
                item_id = str(goal["id"])
                title = _safe_text(goal["title"])
                priority = goal["priority"]
                status = goal["status"]
                created = _parse_day(goal["created_on"])
                target = _parse_day(goal.get("target_date"))
                done_on = _parse_day(goal.get("done_on"))
                if not item_id or item_id in goal_ids or priority not in ("low", "normal", "high"):
                    raise ValueError("invalid goal fields")
                if status not in ("active", "done") or (status == "done") != (done_on is not None):
                    raise ValueError("invalid goal state")
                goal_ids.add(item_id)
                goals.append({
                    "id": item_id, "title": title, "target_date": target,
                    "priority": priority, "status": status,
                    "created_on": created, "done_on": done_on,
                })
            except Exception as exc:
                raise LifeOSError("يحتوي ملف حياة OS على هدف غير صالح.") from exc
        routines = []
        routine_ids = set()
        for routine in raw_routines:
            if not isinstance(routine, dict):
                raise LifeOSError("يحتوي سجل الروتين على عنصر غير صالح.")
            try:
                item_id = str(routine["id"])
                title = _safe_text(routine["title"])
                created = _parse_day(routine["created_on"])
                if not item_id or item_id in routine_ids:
                    raise ValueError("invalid routine id")
                routine_ids.add(item_id)
                routines.append({"id": item_id, "title": title, "created_on": created})
            except Exception as exc:
                raise LifeOSError("يحتوي ملف حياة OS على روتين غير صالح.") from exc
        checks: dict[str, list[str]] = {}
        for day, ids in raw_checks.items():
            clean_day = _parse_day(day)
            if not isinstance(ids, list) or len(ids) > _MAX_ROUTINES:
                raise LifeOSError("سجل تنفيذ الروتين اليومي غير صالح.")
            clean_ids = []
            for routine_id in ids:
                if not isinstance(routine_id, str) or routine_id not in routine_ids:
                    raise LifeOSError("سجل تنفيذ الروتين يشير إلى روتين غير معروف.")
                if routine_id not in clean_ids:
                    clean_ids.append(routine_id)
            checks[clean_day] = clean_ids
        self._goals, self._routines, self._checks = goals, routines, checks

    def _save(self) -> None:
        payload = {"goals": self._goals, "routines": self._routines, "checks": self._checks}
        if (
            len(self._goals) > _MAX_GOALS or len(self._routines) > _MAX_ROUTINES
            or len(self._checks) > _MAX_CHECK_DAYS
        ):
            raise LifeOSError("تم بلوغ حد بيانات حياة OS.")
        if has_reparse_component(self._path):
            raise LifeOSError("مسار حياة OS يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._dir.mkdir(parents=True, exist_ok=True)
        if has_reparse_component(self._path):
            raise LifeOSError("مسار حياة OS يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        encoded = json.dumps(payload, ensure_ascii=False, indent=2)
        if len(encoded.encode("utf-8")) > _MAX_STORE_BYTES:
            raise LifeOSError("ملف حياة OS تجاوز حد الحجم الآمن.")
        tmp = self._dir / f".life-os-{uuid.uuid4().hex}.tmp"
        try:
            with tmp.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            if has_reparse_component(self._path):
                raise LifeOSError("مسار حياة OS يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
            os.replace(tmp, self._path)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def add_goal(
        self,
        title: str,
        *,
        target_date: str | None = None,
        priority: str = "normal",
    ) -> dict[str, Any]:
        clean = _safe_text(title)
        if priority not in ("low", "normal", "high"):
            raise LifeOSError("الأولوية يجب أن تكون low أو normal أو high")
        goal = {
            "id": "G-" + uuid.uuid4().hex[:12],
            "title": clean,
            "target_date": _parse_day(target_date),
            "priority": priority,
            "status": "active",
            "created_on": self._today_iso(),
            "done_on": None,
        }
        with self._lock:
            self._load()
            if len(self._goals) >= _MAX_GOALS:
                raise LifeOSError("تم بلوغ الحد الأقصى للأهداف.")
            self._goals.append(goal)
            try:
                self._save()
            except Exception:
                self._goals.pop()
                raise
        return dict(goal)

    def complete_goal(self, goal_id: str) -> dict[str, Any]:
        with self._lock:
            goal = self._find_goal(goal_id)
            previous_status = goal["status"]
            previous_done_on = goal["done_on"]
            goal["status"] = "done"
            goal["done_on"] = self._today_iso()
            try:
                self._save()
            except Exception:
                goal["status"] = previous_status
                goal["done_on"] = previous_done_on
                raise
            return dict(goal)

    def list_goals(self, *, include_done: bool = False) -> list[dict[str, Any]]:
        with self._lock:
            self._load()
            goals = [dict(g) for g in self._goals if include_done or g["status"] == "active"]
            rank = {"high": 0, "normal": 1, "low": 2}
            goals.sort(key=lambda g: (rank.get(g["priority"], 1), g["created_on"]))
            return goals

    def _find_goal(self, goal_id: str) -> dict[str, Any]:
        with self._lock:
            self._load()
            for goal in self._goals:
                if goal["id"] == goal_id:
                    return goal
            raise LifeOSError(f"لا يوجد هدف بالمعرّف {goal_id}")

    def add_routine(self, title: str) -> dict[str, Any]:
        routine = {
            "id": "R-" + uuid.uuid4().hex[:12],
            "title": _safe_text(title),
            "created_on": self._today_iso(),
        }
        with self._lock:
            self._load()
            if len(self._routines) >= _MAX_ROUTINES:
                raise LifeOSError("تم بلوغ الحد الأقصى للروتين.")
            self._routines.append(routine)
            try:
                self._save()
            except Exception:
                self._routines.pop()
                raise
        return dict(routine)

    def list_routines(self) -> list[dict[str, Any]]:
        with self._lock:
            self._load()
            return [dict(r) for r in self._routines]

    def _discard_routine_after_failed_link(self, routine_id: str) -> None:
        """Compensate a newly-created routine when its owning coach link cannot be saved."""
        with self._lock:
            self._load()
            for index, routine in enumerate(self._routines):
                if routine["id"] != routine_id:
                    continue
                removed_checks = {
                    day: list(ids)
                    for day, ids in self._checks.items()
                    if routine_id in ids
                }
                self._routines.pop(index)
                for day, ids in removed_checks.items():
                    remaining = [item for item in ids if item != routine_id]
                    if remaining:
                        self._checks[day] = remaining
                    else:
                        self._checks.pop(day, None)
                try:
                    self._save()
                except Exception:
                    self._routines.insert(index, routine)
                    self._checks.update(removed_checks)
                    raise
                return

    def check_routine(self, routine_id: str, *, day: str | None = None) -> dict[str, Any]:
        with self._lock:
            routine = self._find_routine(routine_id)
            day_iso = _parse_day(day) or self._today_iso()
            if day_iso > self._today_iso():
                raise LifeOSError("لا يمكن تسجيل إنجاز روتين في تاريخ مستقبلي.")
            day_was_present = day_iso in self._checks
            done = self._checks.setdefault(day_iso, [])
            if routine_id not in done:
                if len(done) >= _MAX_ROUTINES:
                    if not day_was_present and not done:
                        self._checks.pop(day_iso, None)
                    raise LifeOSError("تم بلوغ حد تسجيلات الروتين لهذا اليوم.")
                done.append(routine_id)
                try:
                    self._save()
                except Exception:
                    done.remove(routine_id)
                    if not day_was_present and not done:
                        self._checks.pop(day_iso, None)
                    raise
            return {"routine": dict(routine), "day": day_iso, "done": True}

    def routine_streak(self, routine_id: str) -> int:
        with self._lock:
            self._load()
            """أيام متتالية منتهية باليوم (أو بالأمس إن لم يُعلَّم اليوم بعد)."""
            self._find_routine(routine_id)
            today = self._clock()
            cursor = today if self._is_checked(routine_id, today) else today - timedelta(days=1)
            streak = 0
            while self._is_checked(routine_id, cursor):
                streak += 1
                cursor -= timedelta(days=1)
            return streak

    def _is_checked(self, routine_id: str, day: date) -> bool:
        return routine_id in self._checks.get(day.isoformat(), [])

    def _find_routine(self, routine_id: str) -> dict[str, Any]:
        with self._lock:
            self._load()
            for routine in self._routines:
                if routine["id"] == routine_id:
                    return routine
            raise LifeOSError(f"لا يوجد روتين بالمعرّف {routine_id}")

    def _today_iso(self) -> str:
        return self._clock().isoformat()

    def day_brief(self) -> str:
        with self._lock:
            self._load()
            today = self._clock()
            today_iso = today.isoformat()
            lines = [f"حياة OS — ملخص {today_iso}"]

            active = self.list_goals()
            if not active:
                lines.append("أهداف: لا أهداف نشطة بعد.")
            else:
                lines.append(f"أهداف نشطة: {len(active)}")
                for goal in active[:5]:
                    overdue = goal["target_date"] and goal["target_date"] < today_iso
                    suffix = f" (متأخر، كان مستهدف {goal['target_date']})" if overdue else ""
                    lines.append(f"- [{goal['priority']}] {goal['title']}{suffix}")

            if not self._routines:
                lines.append("روتين: لا روتين يومي بعد.")
            else:
                done_now = [r for r in self._routines if self._is_checked(r["id"], today)]
                pending = [r for r in self._routines if not self._is_checked(r["id"], today)]
                lines.append(f"روتين اليوم: تم {len(done_now)} من {len(self._routines)}")
                for routine in done_now:
                    lines.append(f"- تم: {routine['title']}")
                for routine in pending:
                    lines.append(f"- بانتظار: {routine['title']}")

            if self._memory is not None and hasattr(self._memory, "prompt_context"):
                try:
                    context = self._memory.prompt_context()
                except Exception:
                    context = ""
                if context:
                    lines.append("سياق الذاكرة اليومية:")
                    lines.append(str(context)[:5000])

            return "\n".join(lines)
