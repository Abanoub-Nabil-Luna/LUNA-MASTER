"""Catalog feature: LOKY-154 (Study Center data).

طبقة بيانات مركز الدراسة: تجمّع مصادر الطالب في مساحة واحدة —
Today (مستحق اليوم والخطوة التالية)، المقررات، خريطة الإتقان، دفتر الأخطاء،
والامتحانات القادمة. بلا Qt وبلا شبكة: كل الأرقام من ملفات study_data المحلية.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Any

from loky_tutor_engine import MASTERY_WEAK_THRESHOLD

FEATURE_ID = "LOKY-154"
FEATURE_NAME = "مركز الدراسة (طبقة البيانات)"

_ERROR_CARD_PREFIX = "خطأ"


class StudyCenter:
    """عرض موحد فوق StudySuite: أقسام مركز الدراسة جاهزة للعرض."""

    def __init__(self, suite):
        self.suite = suite

    def snapshot(self) -> dict[str, Any]:
        now = datetime.now().astimezone()
        today = now.date()
        digest = self.suite.daily_digest(today)
        profile = self.suite.learner_profile()
        due_cards = self.suite.list_flashcards(due_only=True)
        agenda = self.suite.plan_agenda(today)
        return {
            "today": self._today(digest, due_cards, agenda),
            "courses": self._courses(due_cards),
            "mastery_map": self._mastery_map(profile),
            "error_notebook": self._error_notebook(profile, due_cards),
            "exams": self._exams(today),
        }

    def _today(self, digest: dict[str, Any], due_cards: list[dict[str, Any]],
               agenda: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "date": digest.get("date"),
            "streak": digest.get("streak", {}),
            "study_minutes": digest.get("study_minutes", 0),
            "cards_reviewed": digest.get("cards_reviewed", 0),
            "quiz_attempts": digest.get("quiz_attempts", 0),
            "due_cards": len(due_cards),
            "due_card_samples": [{"id": c.get("id", ""), "question": str(c.get("question", ""))[:120]}
                                 for c in due_cards[:5]],
            "agenda": [{"subject": a.get("subject", ""), "topic": a.get("topic", ""),
                        "minutes": a.get("minutes", 0), "overdue": bool(a.get("overdue")),
                        "number": a.get("number")} for a in agenda[:10]],
        }

    def next_action(self, snapshot: dict[str, Any] | None = None) -> dict[str, str]:
        """الخطوة التالية المقترحة: أولوية للمستحق ثم مهام اليوم ثم نقاط الضعف."""
        snap = snapshot or self.snapshot()
        today = snap["today"]
        if today["due_cards"]:
            return {"command": "راجع بطاقاتي",
                    "reason": f"عندك {today['due_cards']} بطاقة مستحقة للمراجعة."}
        weak = snap["mastery_map"]["weak_topics"]
        if weak:
            return {"command": "اعمل درس علاجي",
                    "reason": f"أضعف موضوع عندك: {weak[0]} — درس علاجي يصلحه."}
        if today["agenda"]:
            task = today["agenda"][0]
            return {"command": "خطة اليوم",
                    "reason": f"مهام اليوم تبدأ بـ«{task['topic']}» ({task['minutes']} دقيقة)."}
        return {"command": "تقدمي الدراسي",
                "reason": "لا مستحق اليوم — راجع تقدمك أو استورد مادة جديدة."}

    def _courses(self, due_cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
        due_by_source: dict[str, int] = {}
        for card in due_cards:
            key = str(card.get("source_id") or "")
            due_by_source[key] = due_by_source.get(key, 0) + 1
        notebook_names = {}
        for notebook in self.suite.list_notebooks():
            for source_id in notebook.get("source_ids", []):
                notebook_names[source_id] = str(notebook.get("title", "دفتر"))
        courses: dict[str, dict[str, Any]] = {}
        for source in self.suite.list_sources():
            subject = str(source.get("subject") or "عام")
            entry = courses.setdefault(subject, {
                "subject": subject, "sources": 0, "notebooks": set(),
                "cards": 0, "cards_due": 0, "exam_date": "", "last_source": ""})
            entry["sources"] += 1
            entry["cards"] += sum(1 for c in self.suite.list_flashcards(source_id=str(source.get("id", ""))))
            entry["cards_due"] += due_by_source.get(str(source.get("id", "")), 0)
            if source.get("id") in notebook_names:
                entry["notebooks"].add(notebook_names[source.get("id")])
            entry["last_source"] = str(source.get("name", ""))[:80]
        exam_by_subject = {}
        for plan in self.suite.list_plans():
            subject = str(plan.get("subject") or "")
            exam = str(plan.get("exam_date") or "")
            if exam and (subject not in exam_by_subject or exam < exam_by_subject[subject]):
                exam_by_subject[subject] = exam
        rows = []
        for subject, entry in courses.items():
            entry["notebooks"] = sorted(entry["notebooks"])
            entry["exam_date"] = exam_by_subject.get(subject, "")
            rows.append(entry)
        rows.sort(key=lambda x: (-(x["cards_due"] + x["cards"]), x["subject"]))
        return rows

    def _mastery_map(self, profile: dict[str, Any]) -> dict[str, Any]:
        topics = profile.get("topics", [])
        return {
            "threshold": MASTERY_WEAK_THRESHOLD,
            "weak_topics": list(profile.get("weak_topics", [])),
            "topics": [{"topic": t.get("topic", ""), "mastery": int(t.get("mastery", 0)),
                        "weak": bool(t.get("weak")), "attempts": int(t.get("attempts", 0)),
                        "hinted": int(t.get("hinted", 0)), "revealed": int(t.get("revealed", 0))}
                       for t in topics],
        }

    def _error_notebook(self, profile: dict[str, Any], due_cards: list[dict[str, Any]]) -> dict[str, Any]:
        entries = []
        for topic in profile.get("topics", []):
            recurring = topic.get("recurring_errors") or []
            if not recurring:
                continue
            entries.append({"topic": topic.get("topic", ""), "mastery": int(topic.get("mastery", 0)),
                            "recurring_errors": recurring[:5]})
        error_cards_due = [c for c in due_cards
                           if str(c.get("source_name", "")).startswith(_ERROR_CARD_PREFIX)]
        return {
            "topics_with_errors": entries,
            "error_cards_due": [{"id": c.get("id", ""), "question": str(c.get("question", ""))[:120]}
                                for c in error_cards_due[:10]],
        }

    def _exams(self, today: date) -> list[dict[str, Any]]:
        readiness_by_subject = {}
        try:
            for row in self.suite.exam_readiness():
                readiness_by_subject[(str(row.get("subject", "")), str(row.get("exam_date", "")))] = row
        except Exception:
            readiness_by_subject = {}
        rows = []
        for plan in self.suite.list_plans():
            try:
                exam = date.fromisoformat(str(plan.get("exam_date")))
            except ValueError:
                continue
            days_left = (exam - today).days
            if days_left < 0:
                continue
            agenda = self.suite.plan_agenda(today)
            agenda = [a for a in agenda if a.get("plan_id") == plan.get("id")]
            readiness = readiness_by_subject.get((str(plan.get("subject", "")), str(plan.get("exam_date", ""))), {})
            rows.append({"subject": plan.get("subject", ""), "exam_date": plan.get("exam_date"),
                         "days_left": days_left, "due_tasks": len(agenda),
                         "first_task": agenda[0].get("topic", "") if agenda else "",
                         "readiness": readiness.get("readiness"),
                         "band": readiness.get("band", ""),
                         "advice": readiness.get("advice", "")})
        rows.sort(key=lambda x: x["days_left"])
        return rows


__all__ = ["FEATURE_ID", "FEATURE_NAME", "StudyCenter"]
