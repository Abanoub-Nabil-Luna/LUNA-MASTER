# -*- coding: utf-8 -*-
"""اختبارات توصيل مرحلة ج بالمسارات الفعلية.

ملف التعلّم يستقبل كل إجابة بحالتها من تصحيح الاختبارات والتعلم الموجّه،
والخطأ يتحول لبطاقة مراجعة FSRS مستحقة الآن، وأمر «حل المسألة» يصل
لمحرك المعلّم الذكي عبر العامل الخلفي الحقيقي (بأسلوب study_harness).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

SAMPLE = ("البناء الضوئي عملية تحول الطاقة الضوئية إلى غذاء في البلاستيدات الخضراء. " * 4)


def _quiz_suite(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path, llm=None)
    source = suite.import_source("علوم", SAMPLE, subject="علوم")
    quiz = suite.generate_quiz(source["id"], count=4,
                               question_types=["mcq", "true_false", "fill_blank"])
    return suite, source, quiz


def test_quiz_grading_feeds_learning_profile_as_independent(tmp_path):
    suite, _source, quiz = _quiz_suite(tmp_path)
    answers = []
    for question in quiz["questions"]:
        if question["type"] == "mcq":
            answers.append(question["correct_index"])
        elif question["type"] == "true_false":
            answers.append(question["correct_boolean"])
        else:
            answers.append(question["answer"])
    result = suite.grade_quiz(quiz["id"], answers)
    assert result["score"] == result["auto_graded"]
    profile = suite.learner_profile()
    assert profile["topics"], "إجابات الاختبار لازم تتسجل في ملف التعلّم"
    for topic in profile["topics"]:
        assert topic["hinted"] == 0 and topic["revealed"] == 0
        assert topic["mastery"] == 100, "كل إجابات الاختبار هنا صحيحة ومستقلة"


def test_wrong_quiz_answer_becomes_due_fsrs_error_card(tmp_path):
    suite, _source, quiz = _quiz_suite(tmp_path)
    wrong = ["x"] * len(quiz["questions"])
    suite.grade_quiz(quiz["id"], wrong)
    cards = suite.list_flashcards()
    error_cards = [c for c in cards if str(c.get("source_name", "")).startswith("خطأ")]
    assert error_cards, "الإجابة الخاطئة لازم تتحول لبطاقة مراجعة"
    assert all(c.get("scheduler") == "fsrs" for c in error_cards)
    due_ids = {c["id"] for c in suite.list_flashcards(due_only=True)}
    assert {c["id"] for c in error_cards} <= due_ids, "بطاقات الخطأ مستحقة الآن"
    profile = suite.learner_profile()
    assert profile["weak_topics"], "كل الإجابات خاطئة → موضوعات ضعيفة"


def test_guided_wrong_answer_records_revealed_not_mastery(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path, llm=None)
    source = suite.import_source("علوم", SAMPLE, subject="علوم")
    suite.start_guided_learning(source["id"], "البناء الضوئي")
    session = suite.continue_guided_learning("إجابة غير متعلقة بالموضوع إطلاقًا")
    profile = suite.learner_profile()
    topic = next(t for t in profile["topics"] if t["revealed"])
    assert topic["attempts"] == 1 and topic["mastery"] == 0, "الإجابة بعد كشف الحل لا تُحتسب إتقانًا"
    assert any(str(c.get("source_name", "")).startswith("خطأ") for c in suite.list_flashcards())
    fresh = suite.start_guided_learning(source["id"], "البناء الضوئي")
    first = fresh["plan"][0]
    suite.continue_guided_learning(first["expected"])
    topics = suite.learner_profile()["topics"]
    assert any(t["mastery"] == 100 for t in topics), "الإجابة المستقلة الصحيحة تُحتسب إتقانًا"


_SOLVER_PAYLOAD = {
    "givens": ["مستطيل طوله 12", "عرضه 3"],
    "required": "المحيط",
    "steps": [{"explanation": "المحيط = 2 × (الطول + العرض)", "expression": "2*(12+3)", "result": 30}],
    "answer": "30",
    "hint": "اجمع الطول والعرض أولًا",
}


def test_tutor_command_reaches_engine_through_real_router(tmp_path):
    def llm(messages, purpose="", max_tokens=0, **k):
        if purpose == "study_stepwise_solve":
            return json.dumps(_SOLVER_PAYLOAD, ensure_ascii=False)
        return "رد"

    ns, log = h.load(tmp_path, llm=llm)
    consumed = ns["handle_media_study_command"]("حل المسألة: مستطيل طوله 12 وعرضه 3 احسب المحيط")
    assert consumed and log["launched"] and log["launched"][-1][0] == "tutor_solve"
    assert log["results"], "العامل لازم يرجع حلًا منسقًا"
    text = str(log["results"][-1][1])
    assert "خطوة بخطوة" in text and "المعطيات" in text
    assert "2*(12+3)" in text and "الإجابة النهائية" in text
    assert "تلميح" in text
    assert not log["errors"], log["errors"]


def test_tutor_command_without_model_degrades_honestly(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    consumed = ns["handle_media_study_command"]("حل خطوة بخطوة: احسب مساحة مربع ضلعه 5")
    assert consumed and log["launched"][-1][0] == "tutor_solve"
    assert log["errors"], "بلا نموذج لازم رسالة إعداد صادقة"
    assert "نموذج" in str(log["errors"][-1][1])
