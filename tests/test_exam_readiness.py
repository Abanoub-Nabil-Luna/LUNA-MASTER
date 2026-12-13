# -*- coding: utf-8 -*-
"""اختبارات جاهزية الامتحان (مرحلة د): تقدير من اختبارات فعلية فقط.

الجاهزية تُحتسب من: نتائج محاولات الاختبارات الحقيقية، إتقان موضوعات
الخطة (الإجابات المستقلة فقط)، بطاقات المادة غير المستحقة، وإنجاز بنود
الخطة — بلا أي تقدير ذاتي، والمكوّن الغائب يُستبعد بصدق.
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_study_suite import StudySuite  # noqa: E402

SAMPLE = ("البناء الضوئي عملية تحول الطاقة الضوئية إلى غذاء في البلاستيدات الخضراء. " * 5)
EXAM = (date.today() + timedelta(days=10)).isoformat()


def _suite_with_plan(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path, llm=None)
    source = suite.import_source("علوم", SAMPLE, subject="علوم")
    suite.create_study_plan("علوم", ["البناء الضوئي", "البلاستيدات"], EXAM, 45)
    return suite, source


def test_readiness_without_any_real_data_is_honest(tmp_path):
    suite, _source = _suite_with_plan(tmp_path)
    rows = suite.exam_readiness()
    assert len(rows) == 1
    row = rows[0]
    assert row["subject"] == "علوم" and row["days_left"] == 10
    assert row["readiness"] is not None, "إنجاز الخطة متاح فعلًا (0%) فيصير مكوّنًا"
    assert row["band"] == "يحتاج عمل" and row["readiness"] <= 30
    assert row["components"]["quiz"] is None and row["components"]["mastery"] is None


def test_readiness_rises_with_real_quiz_results(tmp_path):
    suite, source = _suite_with_plan(tmp_path)
    before = suite.exam_readiness()[0]["readiness"]
    quiz = suite.generate_quiz(source["id"], count=6,
                               question_types=["mcq", "true_false", "fill_blank"])
    answers = []
    for question in quiz["questions"]:
        if question["type"] == "mcq":
            answers.append(question["correct_index"])
        elif question["type"] == "true_false":
            answers.append(question["correct_boolean"])
        else:
            answers.append(question["answer"])
    suite.grade_quiz(quiz["id"], answers)
    after = suite.exam_readiness()[0]
    assert after["components"]["quiz"] is not None, "نتائج الاختبار الحقيقية تدخل الحساب"
    assert after["readiness"] > before, "نتائج ممتازة ترفع الجاهزية"
    assert after["band"] in ("جاهز", "قريب من الجاهزية", "يحتاج عمل")


def test_readiness_falls_with_wrong_answers_and_error_cards(tmp_path):
    suite, source = _suite_with_plan(tmp_path)
    quiz = suite.generate_quiz(source["id"], count=6,
                               question_types=["mcq", "true_false", "fill_blank"])
    suite.grade_quiz(quiz["id"], ["x"] * len(quiz["questions"]))
    row = suite.exam_readiness()[0]
    assert row["components"]["quiz"] == 0.0
    assert any(str(c.get("source_name", "")).startswith("خطأ") for c in suite.list_flashcards(due_only=True)), \
        "بطاقات الأخطاء من هذا التصحيح مستحقة الآن (ظاهرة في دفتر الأخطاء)"
    assert row["readiness"] <= 40
    assert row["band"] == "يحتاج عمل"


def test_readiness_counts_independent_mastery_only_and_filters_subject(tmp_path):
    suite, _source = _suite_with_plan(tmp_path)
    suite.record_answer("البناء الضوئي", "ما البناء الضوئي؟", "independent", True)
    suite.record_answer("البناء الضوئي", "ما البناء الضوئي؟", "revealed", True)
    row = suite.exam_readiness("علوم")[0]
    assert row["components"]["mastery"] == 100, "الإتقان من المستقلة فقط (1/1)"
    assert suite.exam_readiness("مادة غير موجودة") == []
    assert len(suite.exam_readiness()) == 1
