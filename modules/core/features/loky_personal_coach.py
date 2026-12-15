# -*- coding: utf-8 -*-
"""المدرّب الشخصي (النظام 44): تدريب على المهارات فوق حياة OS (31).

قرار بناء موثق (2026-12-15): سلسلة البناء 22 ← 31 ← 44 — المدرّب لا يحتفظ
بذاكرة ولا روتين مستقلَين: المهارات وجلساتها عنده، والروتين اليومي
والتزاماته تُدار عبر LifeOS المحقون. التقارير صادقة: النقص يُقال إنه نقص.
"""
from __future__ import annotations

import json
import os
import threading
import uuid
from datetime import date, timedelta
from pathlib import Path

from modules.foundation.path_safety import has_reparse_component, path_lock
from typing import Any, Callable

FEATURE_ID = "LOKY-044"
_MAX_SKILLS = 500
_MAX_SESSIONS = 10_000
_MAX_STORE_BYTES = 2 * 1024 * 1024


class CoachError(ValueError):
    """خطأ إدخال في مهارة أو جلسة تدريب."""


def _safe_text(value: str, limit: int = 120) -> str:
    text = " ".join(str(value or "").split())
    if not text:
        raise CoachError("النص مطلوب ولا يمكن أن يكون فارغًا")
    if len(text) > limit:
        raise CoachError(f"النص لا يتجاوز {limit} حرفًا")
    return text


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
        self._path = self._dir / "skill_coach.json"
        if has_reparse_component(self._path):
            raise CoachError("مسار المدرّب يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._dir.mkdir(parents=True, exist_ok=True)
        if has_reparse_component(self._path):
            raise CoachError("مسار المدرّب يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._lock = path_lock(self._path)
        self._skills: list[dict[str, Any]] = []
        self._sessions: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if has_reparse_component(self._path):
            raise CoachError("مسار المدرّب يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        if not self._path.exists():
            return
        if self._path.stat().st_size > _MAX_STORE_BYTES:
            raise CoachError("ملف المدرّب تجاوز الحد الآمن.")
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise CoachError("ملف المدرّب تالف؛ لم يتم استبداله تلقائيًا.") from exc
        if not isinstance(loaded, dict):
            raise CoachError("بنية ملف المدرّب غير صالحة.")
        skills = loaded.get("skills", [])
        sessions = loaded.get("sessions", [])
        if (
            not isinstance(skills, list) or len(skills) > _MAX_SKILLS
            or not isinstance(sessions, list) or len(sessions) > _MAX_SESSIONS
        ):
            raise CoachError("حجم أو بنية بيانات المدرّب غير صالحة.")
        clean_skills = []
        skill_ids = set()
        for item in skills:
            if not isinstance(item, dict):
                raise CoachError("يحتوي سجل المهارات على عنصر غير صالح.")
            try:
                item_id = str(item["id"])
                name = _safe_text(item["name"])
                weekly_target = item["weekly_target"]
                created_on = date.fromisoformat(str(item["created_on"])).isoformat()
                routine_id = item.get("routine_id")
                if (
                    not item_id or item_id in skill_ids
                    or not isinstance(weekly_target, int) or isinstance(weekly_target, bool)
                    or not 1 <= weekly_target <= 7
                    or (routine_id is not None and not isinstance(routine_id, str))
                ):
                    raise ValueError("invalid skill")
                skill_ids.add(item_id)
                clean_skills.append({
                    "id": item_id, "name": name, "weekly_target": weekly_target,
                    "routine_id": routine_id, "created_on": created_on,
                })
            except Exception as exc:
                raise CoachError("يحتوي ملف المدرّب على مهارة غير صالحة.") from exc
        clean_sessions = []
        session_ids = set()
        for item in sessions:
            if not isinstance(item, dict):
                raise CoachError("يحتوي سجل الجلسات على عنصر غير صالح.")
            try:
                item_id = str(item["id"])
                skill_id = str(item["skill_id"])
                minutes = item["minutes"]
                day = date.fromisoformat(str(item["day"])).isoformat()
                note = str(item.get("note", "") or "")
                if (
                    not item_id or item_id in session_ids or skill_id not in skill_ids
                    or not isinstance(minutes, int) or isinstance(minutes, bool)
                    or not 1 <= minutes <= 600 or len(note) > 200
                ):
                    raise ValueError("invalid session")
                session_ids.add(item_id)
                clean_sessions.append({
                    "id": item_id, "skill_id": skill_id, "minutes": minutes,
                    "note": note, "day": day,
                })
            except Exception as exc:
                raise CoachError("يحتوي ملف المدرّب على جلسة غير صالحة.") from exc
        self._skills, self._sessions = clean_skills, clean_sessions

    def _save(self) -> None:
        if len(self._skills) > _MAX_SKILLS or len(self._sessions) > _MAX_SESSIONS:
            raise CoachError("تم بلوغ حد بيانات المدرّب.")
        payload = {"skills": self._skills, "sessions": self._sessions}
        if has_reparse_component(self._path):
            raise CoachError("مسار المدرّب يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        self._dir.mkdir(parents=True, exist_ok=True)
        if has_reparse_component(self._path):
            raise CoachError("مسار المدرّب يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
        encoded = json.dumps(payload, ensure_ascii=False, indent=2)
        if len(encoded.encode("utf-8")) > _MAX_STORE_BYTES:
            raise CoachError("ملف المدرّب تجاوز حد الحجم.")
        tmp = self._dir / f".skill-coach-{uuid.uuid4().hex}.tmp"
        try:
            with tmp.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            if has_reparse_component(self._path):
                raise CoachError("مسار المدرّب يحتوي رابطًا رمزيًا أو نقطة إعادة توجيه.")
            os.replace(tmp, self._path)
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def add_skill(self, name: str, *, weekly_target: int = 3) -> dict[str, Any]:
        clean = _safe_text(name)
        if not isinstance(weekly_target, int) or isinstance(weekly_target, bool) or not 1 <= weekly_target <= 7:
            raise CoachError("الهدف الأسبوعي يجب أن يكون عدد جلسات بين 1 و 7")
        skill = {
            "id": "S-" + uuid.uuid4().hex[:12],
            "name": clean,
            "weekly_target": weekly_target,
            "routine_id": None,
            "created_on": self._clock().isoformat(),
        }
        with self._lock:
            self._load()
            if len(self._skills) >= _MAX_SKILLS:
                raise CoachError("تم بلوغ الحد الأقصى للمهارات.")
            self._skills.append(skill)
            try:
                self._save()
            except Exception:
                self._skills.pop()
                raise
        return dict(skill)

    def list_skills(self) -> list[dict[str, Any]]:
        with self._lock:
            self._load()
            return [dict(s) for s in self._skills]

    def _find(self, skill_id: str) -> dict[str, Any]:
        with self._lock:
            self._load()
            for skill in self._skills:
                if skill["id"] == skill_id:
                    return skill
            raise CoachError(f"لا توجد مهارة بالمعرّف {skill_id}")

    def log_practice(self, skill_id: str, minutes: int, *, note: str = "") -> dict[str, Any]:
        self._find(skill_id)
        if not isinstance(minutes, int) or isinstance(minutes, bool) or not 1 <= minutes <= 600:
            raise CoachError("مدة الجلسة يجب أن تكون بين 1 و 600 دقيقة")
        session = {
            "id": "P-" + uuid.uuid4().hex[:12],
            "skill_id": skill_id,
            "minutes": minutes,
            "note": _safe_text(note, 200) if note else "",
            "day": self._clock().isoformat(),
        }
        with self._lock:
            self._load()
            self._find(skill_id)
            if len(self._sessions) >= _MAX_SESSIONS:
                raise CoachError("تم بلوغ الحد الأقصى لجلسات التدريب.")
            self._sessions.append(session)
            try:
                self._save()
            except Exception:
                self._sessions.pop()
                raise
        return dict(session)

    def attach_routine(self, skill_id: str) -> dict[str, Any]:
        """يربط المهارة بروتين يومي مع تعويض الإنشاء إذا فشل حفظ الرابط."""
        with self._lock:
            skill = self._find(skill_id)
            previous_routine_id = skill.get("routine_id")
            if previous_routine_id:
                existing = {item["id"] for item in self._life.list_routines()}
                if previous_routine_id in existing:
                    return {
                        "skill": dict(skill),
                        "routine_id": previous_routine_id,
                        "created": False,
                    }

            routine = self._life.add_routine(f"تدريب: {skill['name']}")
            skill["routine_id"] = routine["id"]
            try:
                self._save()
            except Exception:
                skill["routine_id"] = previous_routine_id
                try:
                    self._life._discard_routine_after_failed_link(routine["id"])
                except Exception as cleanup_error:
                    raise CoachError(
                        "فشل حفظ ربط المهارة، وتعذر حفظ التراجع عن الروتين المنشأ؛ "
                        "يلزم فحص سجل حياة OS."
                    ) from cleanup_error
                raise
            return {"skill": dict(skill), "routine_id": routine["id"], "created": True}

    def weekly_report(self) -> dict[str, Any]:
        with self._lock:
            self._load()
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
