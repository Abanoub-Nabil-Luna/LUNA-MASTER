# -*- coding: utf-8 -*-
"""مرحلة هـ — طبقة بيانات مركز الدراسة: Today والمقررات والإتقان ودفتر الأخطاء."""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_study_suite import StudySuite  # noqa: E402
from study_center import StudyCenter  # noqa: E402

SOON = (date.today() + timedelta(days=10)).isoformat()


def _suite_with_content(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path)
    source = suite.import_source(
        "أحياء", "المايتوكوندريا مصنع الطاقة في الخلية وتنتج ATP عبر التنفس الخلوي. " * 6, subject="أحياء")
    cards = suite.generate_flashcards(source["id"], count=4)
    assert cards
    return suite, source, cards


def test_today_section_counts_due_cards_and_agenda(tmp_path):
    suite, source, cards = _suite_with_content(tmp_path)
    exam = (date.today() + timedelta(days=6)).isoformat()
    suite.create_study_plan("أحياء", ["الخلية", "التنفس الخلوي"], exam, 45)
    center = StudyCenter(suite)
    snap = center.snapshot()
    today = snap["today"]
    assert today["due_cards"] == len(suite.list_flashcards(due_only=True))
    assert today["due_card_samples"] and today["due_card_samples"][0]["question"]
    assert today["agenda"], "مهام الخطة المستحقة اليوم يجب أن تظهر"
    assert today["agenda"][0]["subject"] == "أحياء"
    assert today["streak"] and "current" in today["streak"]


def test_courses_grouped_by_subject_with_due_and_exam(tmp_path):
    suite, source, cards = _suite_with_content(tmp_path)
    suite.import_source("مذكرة كيمياء", "الذرة تتكون من نواة وإلكترونات تدور حولها. " * 6, subject="كيمياء")
    suite.create_study_plan("أحياء", ["الخلية"], SOON, 45)
    snap = StudyCenter(suite).snapshot()
    by_subject = {c["subject"]: c for c in snap["courses"]}
    assert set(by_subject) == {"أحياء", "كيمياء"}
    assert by_subject["أحياء"]["sources"] == 1
    assert by_subject["أحياء"]["cards"] == len(suite.list_flashcards(source_id=source["id"])) >= 1
    assert by_subject["أحياء"]["exam_date"] == SOON
    assert by_subject["أحياء"]["cards_due"] == by_subject["أحياء"]["cards"]
    assert by_subject["كيمياء"]["cards_due"] == 0


def test_mastery_map_and_error_notebook_from_profile(tmp_path):
    suite, source, cards = _suite_with_content(tmp_path)
    suite.record_answer("الوراثة", "س1", "independent", False, error_type="خلط الجينات")
    suite.record_answer("الوراثة", "س2", "independent", False, error_type="خلط الجينات")
    suite.record_answer("التنفس الخلوي", "س1", "independent", True)
    suite.record_error_flashcard("الوراثة", "ما الفرق بين الجين والليل؟", "الجين مقطع من DNA")
    snap = StudyCenter(suite).snapshot()
    mastery = snap["mastery_map"]
    topics = {t["topic"]: t for t in mastery["topics"]}
    assert topics["الوراثة"]["weak"] is True and topics["الوراثة"]["mastery"] == 0
    assert topics["التنفس الخلوي"]["mastery"] == 100 and not topics["التنفس الخلوي"]["weak"]
    notebook = snap["error_notebook"]
    assert notebook["topics_with_errors"][0]["recurring_errors"][0]["type"] == "خلط الجينات"
    assert notebook["error_cards_due"], "بطاقة الخطأ المستحقة يجب أن تظهر في دفتر الأخطاء"


def test_exams_sorted_by_days_left(tmp_path):
    suite = StudySuite(tmp_path)
    near = (date.today() + timedelta(days=3)).isoformat()
    far = (date.today() + timedelta(days=30)).isoformat()
    suite.create_study_plan("رياضيات", ["جبر"], near, 45)
    suite.create_study_plan("فيزياء", ["ميكانيكا"], far, 45)
    snap = StudyCenter(suite).snapshot()
    exams = snap["exams"]
    assert [e["subject"] for e in exams] == ["رياضيات", "فيزياء"]
    assert exams[0]["days_left"] == 3 and exams[0]["due_tasks"] >= 1


def test_next_action_priority_due_cards_then_weak_then_agenda(tmp_path):
    suite, source, cards = _suite_with_content(tmp_path)
    center = StudyCenter(suite)
    snap = center.snapshot()
    assert center.next_action(snap)["command"] == "راجع بطاقاتي"
    suite2 = StudySuite(tmp_path / "no_cards")
    suite2.record_answer("مشتقات", "س1", "independent", False)
    snap2 = StudyCenter(suite2).snapshot()
    assert center.next_action(snap2)["command"] == "اعمل درس علاجي"


def test_offline_snapshot_needs_no_model(tmp_path):
    suite, source, cards = _suite_with_content(tmp_path)
    assert suite.llm is None
    snap = StudyCenter(suite).snapshot()
    assert snap["today"]["due_cards"] >= 1 and snap["courses"]


def test_learner_profile_section_separates_answer_states(tmp_path):
    suite, source, cards = _suite_with_content(tmp_path)
    suite.record_answer("الوراثة", "س1", "independent", True, subject="أحياء")
    suite.record_answer("الوراثة", "س2", "hinted", True, subject="أحياء")
    suite.record_answer("الوراثة", "س3", "revealed", False, subject="أحياء")
    section = StudyCenter(suite).snapshot()["learner_profile"]
    topic = next(t for t in section["topics"] if t["topic"] == "الوراثة")
    assert topic["attempts"] == 3 and topic["independent_attempts"] == 1
    assert topic["hinted"] == 1 and topic["hinted_correct"] == 1
    assert topic["revealed"] == 1


def test_plans_section_shows_progress_and_due(tmp_path):
    suite, source, cards = _suite_with_content(tmp_path)
    near = (date.today() + timedelta(days=3)).isoformat()
    plan = suite.create_study_plan("أحياء", ["الخلية", "الوراثة"], near, 45)
    snap = StudyCenter(suite).snapshot()
    row = next(p for p in snap["plans"] if p["id"] == plan["id"])
    assert row["items_total"] >= 1 and row["items_done"] == 0
    assert row["due_today"] + row["overdue"] >= 1 or row["next_topic"]


def test_tutor_section_reports_active_session(tmp_path):
    pytest.importorskip("sympy")
    suite, source, cards = _suite_with_content(tmp_path)
    snap = StudyCenter(suite).snapshot()
    assert snap["tutor"]["active"] is False
    import json
    suite._save_rows("tutor_sessions", [{
        "id": "t1", "status": "active", "question": "مسألة قوة",
        "steps": [{"n": 1, "explanation": "احسب", "expression": "3*4", "result": 12}],
        "index": 0, "hints_used": 1, "wrong_attempts": 2,
        "verification_engine": "sympy", "messages": []}])
    section = StudyCenter(suite).snapshot()["tutor"]
    assert section["active"] is True and section["step"] == 1 and section["steps_total"] == 1
    assert section["hints_used"] == 1 and section["wrong_attempts"] == 2


def test_reports_section_totals_from_real_data(tmp_path):
    suite, source, cards = _suite_with_content(tmp_path)
    suite.record_study_session("أحياء", 25)
    reports = StudyCenter(suite).snapshot()["reports"]
    assert reports["totals"]["sources"] >= 1
    assert reports["today_minutes"] >= 25
    assert reports["totals"]["flashcards"] >= 1
