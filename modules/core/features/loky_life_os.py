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
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable

FEATURE_ID = "LOKY-031"


class LifeOSError(ValueError):
    """خطأ إدخال في هدف أو روتين."""


def _today() -> date:
    return date.today()


def _safe_text(value: str, limit: int = 200) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise LifeOSError("النص مطلوب ولا يمكن أن يكون فارغًا")
    return text[:limit]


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
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "life_os.json"
        self._memory = memory
        self._clock = clock or _today
        self._goals: list[dict[str, Any]] = []
        self._routines: list[dict[str, Any]] = []
        self._checks: dict[str, list[str]] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return  # ملف تالف: بداية نظيفة بصدق بدل الانهيار
        if not isinstance(loaded, dict):
            return
        self._goals = [g for g in loaded.get("goals", []) if isinstance(g, dict)]
        self._routines = [r for r in loaded.get("routines", []) if isinstance(r, dict)]
        checks = loaded.get("checks", {})
        if isinstance(checks, dict):
            self._checks = {
                k: [rid for rid in v if isinstance(rid, str)]
                for k, v in checks.items()
                if isinstance(k, str) and isinstance(v, list)
            }

    def _save(self) -> None:
        payload = {"goals": self._goals, "routines": self._routines, "checks": self._checks}
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self._path)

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
            "id": "G-" + uuid.uuid4().hex[:6],
            "title": clean,
            "target_date": _parse_day(target_date),
            "priority": priority,
            "status": "active",
            "created_on": self._today_iso(),
            "done_on": None,
        }
        self._goals.append(goal)
        self._save()
        return dict(goal)

    def complete_goal(self, goal_id: str) -> dict[str, Any]:
        goal = self._find_goal(goal_id)
        goal["status"] = "done"
        goal["done_on"] = self._today_iso()
        self._save()
        return dict(goal)

    def list_goals(self, *, include_done: bool = False) -> list[dict[str, Any]]:
        goals = [dict(g) for g in self._goals if include_done or g["status"] == "active"]
        rank = {"high": 0, "normal": 1, "low": 2}
        goals.sort(key=lambda g: (rank.get(g["priority"], 1), g["created_on"]))
        return goals

    def _find_goal(self, goal_id: str) -> dict[str, Any]:
        for goal in self._goals:
            if goal["id"] == goal_id:
                return goal
        raise LifeOSError(f"لا يوجد هدف بالمعرّف {goal_id}")

    def add_routine(self, title: str) -> dict[str, Any]:
        routine = {
            "id": "R-" + uuid.uuid4().hex[:6],
            "title": _safe_text(title),
            "created_on": self._today_iso(),
        }
        self._routines.append(routine)
        self._save()
        return dict(routine)

    def list_routines(self) -> list[dict[str, Any]]:
        return [dict(r) for r in self._routines]

    def check_routine(self, routine_id: str, *, day: str | None = None) -> dict[str, Any]:
        routine = self._find_routine(routine_id)
        day_iso = _parse_day(day) or self._today_iso()
        done = self._checks.setdefault(day_iso, [])
        if routine_id not in done:
            done.append(routine_id)
            self._save()
        return {"routine": dict(routine), "day": day_iso, "done": True}

    def routine_streak(self, routine_id: str) -> int:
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
        for routine in self._routines:
            if routine["id"] == routine_id:
                return routine
        raise LifeOSError(f"لا يوجد روتين بالمعرّف {routine_id}")

    def _today_iso(self) -> str:
        return self._clock().isoformat()

    def day_brief(self) -> str:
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
                lines.append(str(context))

        return "\n".join(lines)
