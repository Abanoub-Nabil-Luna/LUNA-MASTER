# -*- coding: utf-8 -*-
"""اختبارات المساعد الاستباقي للدراسة (قسم 10.13 من مواصفة النظام).

توصيات مبنية على بيانات فعلية فقط (بطاقات مستحقة، إتقان من ملف المتعلم،
أخطاء متكررة، امتحانات قريبة، مهام متأخرة، سلسلة مهددة) — كل توصية بدليلها،
قابلة للتجاهل (تعود إذا زاد الدليل) وللإيقاف بأمر المستخدم. المسار الحقيقي
مُختبَر عبر موجّه الأوامر والعامل الخلفي (study_harness).
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

SOON = (date.today() + timedelta(days=5)).isoformat()
PAST = (date.today() - timedelta(days=2)).isoformat()


def _kinds(data):
    return [r["kind"] for r in data["recommendations"]]


def _rec(data, kind):
    return next((r for r in data["recommendations"] if r["kind"] == kind), None)


# ---------------------------------------------------------------- صدق الغياب

def test_fresh_suite_gives_no_recommendations_honestly(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    data = suite.proactive_recommendations()
    assert data["enabled"] is True
    assert data["recommendations"] == []
    assert "لا توصيات" in data["summary"]


# ---------------------------------------------------------------- البطاقات المستحقة

def test_due_cards_recommendation_with_count(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.record_error_flashcard("المشتقات", "ما ناتع اشتقاق x²؟", "2x", subject="رياضيات")
    rec = _rec(suite.proactive_recommendations(), "due")
    assert rec and "1 بطاقة" in rec["message"] and rec["evidence"] == 1


# ---------------------------------------------------------------- نقاط الضعف بأدلة

def test_weak_topic_needs_evidence_and_carries_mastery(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    for _ in range(3):
        suite.record_answer("التكامل", "ما تكامل x؟", "independent", False, subject="رياضيات")
    rec = _rec(suite.proactive_recommendations(), "weak")
    assert rec and rec["evidence"] == 3 and "التكامل" in rec["message"]
    assert "رياضيات" in rec["message"]


def test_weak_topic_without_enough_attempts_not_recommended(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.record_answer("التكامل", "ما تكامل x؟", "independent", False, subject="رياضيات")
    assert _rec(suite.proactive_recommendations(), "weak") is None


def test_weak_topics_of_different_subjects_not_merged(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    for subject in ("فيزياء", "أحياء"):
        for _ in range(3):
            suite.record_answer("النواة", "سؤال؟", "independent", False, subject=subject)
    weak = [r for r in suite.proactive_recommendations()["recommendations"]
            if r["kind"] == "weak"]
    assert {("فيزياء" in r["message"], "أحياء" in r["message"]) for r in weak} >= {(True, False), (False, True)}


# ---------------------------------------------------------------- الأخطاء المتكررة والمفاهيم الخاطئة

def test_repeated_error_recommended_at_two_or_more(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.record_answer("الزخم", "س1", "independent", False, error_type="إشارة", subject="فيزياء")
    assert _rec(suite.proactive_recommendations(), "error") is None
    suite.record_answer("الزخم", "س2", "independent", False, error_type="إشارة", subject="فيزياء")
    rec = _rec(suite.proactive_recommendations(), "error")
    assert rec and rec["evidence"] == 2 and "إشارة" in rec["message"]


def test_misconception_recommendation_when_repeated_without_recovery(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    for question in ("س1", "س2", "س3"):
        suite.record_answer("الزخم", question, "independent", False,
                            error_type="إشارة", subject="فيزياء")
    rec = _rec(suite.proactive_recommendations(), "misconception")
    assert rec and "مفهوم خاطئ" in rec["message"] and rec["priority"] == 1


# ---------------------------------------------------------------- الامتحانات والمهام والسلسلة

def test_upcoming_exam_within_week_recommended(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.create_adaptive_plan("فيزياء", ["الزخم"], SOON, 45)
    rec = _rec(suite.proactive_recommendations(), "exam")
    assert rec and "فيزياء" in rec["message"] and "5 يوم" in rec["message"]


def test_exam_far_away_not_recommended(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    far = (date.today() + timedelta(days=30)).isoformat()
    suite.create_adaptive_plan("فيزياء", ["الزخم"], far, 45)
    assert _rec(suite.proactive_recommendations(), "exam") is None


def test_overdue_plan_tasks_recommended_with_reassure(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.create_study_plan("فيزياء", ["الزخم"], SOON, 45)
    plans = suite._rows("plans")
    plans[0]["schedule"][0]["date"] = PAST
    suite._save_rows("plans", plans)
    rec = _rec(suite.proactive_recommendations(), "overdue")
    assert rec and rec["evidence"] == 1 and "يعيد توزيعها" in rec["message"]


def test_streak_at_risk_recommended_only_when_not_studied_today(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.streak.record(date.today() - timedelta(days=1))
    suite.streak.record(date.today() - timedelta(days=2))
    rec = _rec(suite.proactive_recommendations(), "streak")
    assert rec and rec["evidence"] == 2 and "سلسلتك" in rec["message"]
    suite.streak.record(date.today())
    assert _rec(suite.proactive_recommendations(), "streak") is None


# ---------------------------------------------------------------- التجاهل والإيقاف

def test_dismiss_hides_recommendation_until_evidence_grows(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.record_error_flashcard("المشتقات", "س1", "2x", subject="رياضيات")
    data = suite.proactive_recommendations()
    rec = _rec(data, "due")
    assert suite.dismiss_recommendation(rec["id"]) is not None
    assert _rec(suite.proactive_recommendations(), "due") is None
    suite.record_error_flashcard("التكامل", "س2", "x³/3", subject="رياضيات")
    again = _rec(suite.proactive_recommendations(), "due")
    assert again and again["evidence"] == 2, "التوصية تعود عندما يزيد الدليل"


def test_dismissed_same_evidence_stays_hidden(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.record_error_flashcard("المشتقات", "س1", "2x", subject="رياضيات")
    rec = _rec(suite.proactive_recommendations(), "due")
    suite.dismiss_recommendation(rec["id"])
    assert _rec(suite.proactive_recommendations(), "due") is None


def test_dismiss_unknown_id_returns_none(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    assert suite.dismiss_recommendation("due-99") is None


def test_disable_and_enable_toggle(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.record_error_flashcard("المشتقات", "س1", "2x", subject="رياضيات")
    suite.set_proactive_enabled(False)
    data = suite.proactive_recommendations()
    assert data["enabled"] is False and data["recommendations"] == []
    assert "متوقفة" in data["summary"]
    suite.set_proactive_enabled(True)
    assert _rec(suite.proactive_recommendations(), "due") is not None


# ---------------------------------------------------------------- مركز الدراسة والمسار الحقيقي

def test_study_center_snapshot_carries_proactive(tmp_path):
    from study_center import StudyCenter
    suite = StudySuite(tmp_path, llm=None)
    suite.record_error_flashcard("المشتقات", "س1", "2x", subject="رياضيات")
    snap = StudyCenter(suite).snapshot()
    assert snap["proactive"]["enabled"] is True
    assert any(r["message"] for r in snap["proactive"]["recommendations"])


def test_proactive_commands_reach_real_engine_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns["attachments_ref"]()[:] = []
    suite = ns["STUDY_SUITE"]
    suite.record_error_flashcard("المشتقات", "س1", "2x", subject="رياضيات")

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("توصيات دراستي")
    assert log["launched"][-1][0] == "proactive_recommendations" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "التوصيات الاستباقية" in text and "بطاقة مستحقة" in text
    rec_id = text.split("[")[1].split("]")[0]

    assert run(f"تجاهل التوصية {rec_id}")
    assert log["launched"][-1][0] == "proactive_dismiss" and not log["errors"]
    assert "إخفاء" in str(log["results"][-1][1])
    suite_id_check = suite.proactive_recommendations()
    assert all(r["id"] != rec_id for r in suite_id_check["recommendations"])

    assert run("أوقف توصيات الدراسة")
    assert log["launched"][-1][0] == "proactive_off" and not log["errors"]
    assert suite.proactive_recommendations()["enabled"] is False

    assert run("شغّل توصيات الدراسة")
    assert log["launched"][-1][0] == "proactive_on" and not log["errors"]
    assert suite.proactive_recommendations()["enabled"] is True


def test_proactive_empty_and_unknown_dismiss_via_router_are_honest(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns["attachments_ref"]()[:] = []

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("توصيات دراستي")
    text = str(log["results"][-1][1])
    assert "لا توصيات" in text and not log["errors"]

    assert run("تجاهل التوصية due-9")
    assert "مفيش توصية" in str(log["results"][-1][1])
