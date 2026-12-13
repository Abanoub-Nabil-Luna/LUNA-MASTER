# -*- coding: utf-8 -*-
"""اختبار وضع عدم الاتصال لنظام الدراسة (مرحلة هـ).

يغطي مسارات LLM=None (بلا إنترنت ولا مزود نموذج): استيراد المصادر،
بطاقات محلية، مراجعة FSRS بالحزمة المثبتة، الخطط، ملف التعلّم، وتدهور
صادق (رسالة واضحة بدل انهيار) عند الحاجة للنموذج.
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_study_suite import StudySuite  # noqa: E402

SOURCE_TEXT = (
    "المايتوكوندريا مصنع الطاقة في الخلية وتنتج ATP عبر التنفس الخلوي. "
    "البلاستيدات الخضراء تقوم بالبناء الضوئي وتحوّل ضوء الشمس إلى غذاء. "
) * 5


@pytest.fixture
def offline(tmp_path):
    return StudySuite(tmp_path, llm=None)


def test_offline_import_search_and_notebook(offline):
    source = offline.import_source("أحياء", SOURCE_TEXT, subject="أحياء")
    stored = offline.get_source(source["id"])
    assert stored and "المايتوكوندريا" in stored["text"]
    hits = offline.search_sources("التنفس الخلوي")
    assert hits and hits[0].get("source_name") == "أحياء"
    notebook = offline.create_notebook("دفتر الأحياء", subject="أحياء")
    assert offline.add_source_to_notebook(notebook["id"], source["id"])
    assert len(offline.notebook_sources(notebook["id"])) == 1


def test_offline_flashcards_are_local_and_review_moves_due_date(offline):
    pytest.importorskip("fsrs")
    source = offline.import_source("أحياء", SOURCE_TEXT, subject="أحياء")
    cards = offline.generate_flashcards(source["id"], count=4)
    assert len(cards) >= 1
    for card in cards:
        assert card.get("question") and card.get("answer")
    card = cards[0]
    assert card.get("scheduler") == "fsrs" or card.get("fsrs"), "البطاقة يجب أن تُخزَّن بحالة FSRS"
    updated = offline.review_flashcard(card["id"], 3)
    assert updated.get("due_at"), "المراجعة يجب أن تحدد موعد استحقاق جديد"
    assert updated.get("reviews", 0) >= 1
    assert "repetitions" not in updated and "ease" not in updated, "لا يجوز بقاء حقول SM-2 القديمة"


def test_offline_plan_and_agenda(offline):
    exam = (date.today() + timedelta(days=7)).isoformat()
    plan = offline.create_study_plan("أحياء", ["الخلية", "التنفس الخلوي", "البناء الضوئي"], exam, 45)
    assert plan.get("id")
    agenda = offline.plan_agenda(date.today())
    assert agenda and agenda[0].get("topic")
    assert offline.mark_plan_item(plan["id"], 0, True)
    adaptive = offline.create_adaptive_plan("أحياء", ["الخلية", "التنفس الخلوي"], exam, 45)
    assert adaptive.get("id") != plan.get("id")


def test_offline_learning_profile_counts_answer_states(offline):
    offline.record_answer("الخلية", "ما وظيفة المايتوكوندريا؟", "independent", True)
    offline.record_answer("الخلية", "ما وظيفة المايتوكوندريا؟", "hinted", True)
    offline.record_answer("الخلية", "ما وظيفة الريبوسوم؟", "revealed", True)
    profile = offline.learner_profile()
    topic = next(t for t in profile["topics"] if t["topic"] == "الخلية")
    assert topic["attempts"] == 3
    assert topic["hinted"] == 1 and topic["revealed"] == 1
    assert topic["mastery"] == 100, "الإتقان من الإجابات المستقلة فقط (1/1)"
    assert not any(t["topic"] == "الخلية" for t in profile["weak_topics"])


def test_offline_honest_degradation_when_model_required(offline):
    source = offline.import_source("أحياء", SOURCE_TEXT, subject="أحياء")
    summary = offline.summarize(source["id"])
    assert summary, "الملخص المحلي البديل يجب أن يعمل دون نموذج"
    assert "المايتوكوندريا" in summary or len(summary) > 40
    with pytest.raises(Exception) as exc:
        offline._call_llm("نظام", "رسالة")
    assert "نموذج" in str(exc.value) or "LLM" in str(exc.value) or "مزود" in str(exc.value)


def test_offline_study_center_snapshot_works_without_model(offline):
    from study_center import StudyCenter

    offline.import_source("أحياء", SOURCE_TEXT, subject="أحياء")
    exam = (date.today() + timedelta(days=5)).isoformat()
    offline.create_study_plan("أحياء", ["الخلية"], exam, 30)
    snap = StudyCenter(offline).snapshot()
    assert snap["today"]["streak"] is not None
    assert snap["courses"] and snap["courses"][0]["subject"] == "أحياء"
    assert snap["mastery_map"]["threshold"] > 0
