# -*- coding: utf-8 -*-
"""المدرّب الشخصي (النظام 44): تدريب على المهارات فوق حياة OS (31).

قرار بناء موثق (2026-12-15): سلسلة البناء 22 ← 31 ← 44 — المدرّب لا يحتفظ
بذاكرة ولا روتين مستقلَين: المهارات وجلساتها عنده، والروتين اليومي
والتزاماته تُدار عبر LifeOS المحقون. التقارير صادقة: النقص يُقال إنه نقص.
"""
from __future__ import annotations

import json
import os
import uuid
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable

FEATURE_ID = "LOKY-044"


class CoachError(ValueError):
    """خطأ إدخال في مهارة أو جلسة تدريب."""


def _safe_text(value: str, limit: int = 120) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise CoachError("النص مطلوب ولا يمكن أن يكون فارغًا")
    return text[:limit]


class SkillCoach:
    """مهارات وجلسات تدريب أسبوعية، بروتين يومي مفروض على LifeOS."""

    def __init__(
        self,
        project_dir: str | Path,
        life_os: Any,
        *,
        clock: Callable[[], date] | None = None,
    ):
        if life_os is None:
            raise CoachError("المدرّب يتطلب حياة OS محقونة (31) — لا عمل بدونها")
        self._life = life_os
        self._clock = clock or date.today
        self._dir = Path(project_dir)
        self._dir.mkdir(parents=True, exist_ok=True)
        self._path = self._dir / "skill_coach.json"
        self._skills: list[dict[str, Any]] = []
        self._sessions: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(loaded, dict):
            return
        self._skills = [s for s in loaded.get("skills", []) if isinstance(s, dict)]
        self._sessions = [s for s in loaded.get("sessions", []) if isinstance(s, dict)]

    def _save(self) -> None:
        payload = {"skills": self._skills, "sessions": self._sessions}
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self._path)

    def add_skill(self, name: str, *, weekly_target: int = 3) -> dict[str, Any]:
        clean = _safe_text(name)
        if not isinstance(weekly_target, int) or isinstance(weekly_target, bool) or not 1 <= weekly_target <= 7:
            raise CoachError("الهدف الأسبوعي يجب أن يكون عدد جلسات بين 1 و 7")
        skill = {
            "id": "S-" + uuid.uuid4().hex[:6],
            "name": clean,
            "weekly_target": weekly_target,
            "routine_id": None,
            "created_on": self._clock().isoformat(),
        }
        self._skills.append(skill)
        self._save()
        return dict(skill)

    def list_skills(self) -> list[dict[str, Any]]:
        return [dict(s) for s in self._skills]

    def _find(self, skill_id: str) -> dict[str, Any]:
        for skill in self._skills:
            if skill["id"] == skill_id:
                return skill
        raise CoachError(f"لا توجد مهارة بالمعرّف {skill_id}")

    def log_practice(self, skill_id: str, minutes: int, *, note: str = "") -> dict[str, Any]:
        self._find(skill_id)
        if not isinstance(minutes, int) or isinstance(minutes, bool) or not 1 <= minutes <= 600:
            raise CoachError("مدة الجلسة يجب أن تكون بين 1 و 600 دقيقة")
        session = {
            "id": "P-" + uuid.uuid4().hex[:6],
            "skill_id": skill_id,
            "minutes": minutes,
            "note": _safe_text(note, 200) if note else "",
            "day": self._clock().isoformat(),
        }
        self._sessions.append(session)
        self._save()
        return dict(session)

    def attach_routine(self, skill_id: str) -> dict[str, Any]:
        """يربط المهارة بروتين يومي في حياة OS — بدون ازدواج."""
        skill = self._find(skill_id)
        if skill.get("routine_id"):
            return {"skill": dict(skill), "routine_id": skill["routine_id"], "created": False}
        routine = self._life.add_routine(f"تدريب: {skill['name']}")
        skill["routine_id"] = routine["id"]
        self._save()
        return {"skill": dict(skill), "routine_id": routine["id"], "created": True}

    def weekly_report(self) -> dict[str, Any]:
        today = self._clock()
        week_start = today - timedelta(days=6)
        per_skill = []
        for skill in self._skills:
            sessions = [
                s for s in self._sessions
                if s["skill_id"] == skill["id"]
                and week_start.isoformat() <= s["day"] <= today.isoformat()
            ]
            minutes = sum(int(s["minutes"]) for s in sessions)
            per_skill.append({
                "id": skill["id"],
                "name": skill["name"],
                "sessions": len(sessions),
                "minutes": minutes,
                "weekly_target": skill["weekly_target"],
                "met": len(sessions) >= skill["weekly_target"],
            })
        return {
            "week_start": week_start.isoformat(),
            "week_end": today.isoformat(),
            "skills": per_skill,
        }

    def report_text(self) -> str:
        report = self.weekly_report()
        lines = [f"المدرّب الشخصي — الأسبوع {report['week_start']} ← {report['week_end']}"]
        if not report["skills"]:
            lines.append("لا مهارات مسجلة بعد.")
        for item in report["skills"]:
            state = "مستهدف مُحقق" if item["met"] else f"نقص: {item['weekly_target'] - item['sessions']} جلسة"
            lines.append(
                f"- {item['name']}: {item['sessions']}/{item['weekly_target']} جلسات "
                f"({item['minutes']} دقيقة) — {state}"
            )
        return "\n".join(lines)
