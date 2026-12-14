# -*- coding: utf-8 -*-
"""اختبارات العرض التعليمي التفاعلي (المواصفة: عرض تعليمي تفاعلي بأسئلة خلال العرض).

أسئلة العرض من مولّد الاختبارات الحقيقي (بديل محلي من النص هنا لأن الاختبارات
بلا نموذج) وفحص الجودة نفسه — والإجابات تتسجل في ملف المتعلم بنفس مسار أي إجابة.
كل شيء عبر StudySuite وموجّه الأوامر الحقيقيين — بلا Mock.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite, StudySuiteError  # noqa: E402

BIOLOGY = ("الخلية هي الوحدة الأساسية لبناء الكائنات الحية وأداؤها للوظائف الحيوية. "
           "تحتوي الخلية على النواة التي تحفظ المادة الوراثية وتنظم عمليات الخلية. "
           "الميتوكوندريا هي مسؤول التنفس الخلوي وإنتاج الطاقة على شكل ATP. "
           "الرايبوسومات تقوم ببناء البروتينات اللازمة للخلية حسب الشفرة الوراثية. "
           "الغشاء الخلوي ينظم مرور المواد داخل الخلية وخارجها باختيارية. " * 2)


def _suite(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    src = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    return suite, src


def test_start_builds_interleaved_slides_with_valid_questions(tmp_path):
    suite, src = _suite(tmp_path)
    item = suite.start_interactive_presentation(src["id"], slide_count=4)
    assert item["slides"], "عرض بشرائح فعلية"
    kinds = [s["kind"] for s in item["slides"]]
    assert "content" in kinds and "question" in kinds, "تبادل محتوى وأسئلة"
    for slide in item["slides"]:
        if slide["kind"] == "question":
            question = slide["question"]
            assert len(question.get("options", [])) == 4
            assert isinstance(question.get("correct_index"), int)
    assert item["position"] == 0 and item["completed"] is False


def test_start_uses_latest_source_and_refuses_without_any(tmp_path):
    suite, src = _suite(tmp_path)
    item = suite.start_interactive_presentation("")
    assert item["source_id"] == src["id"]
    empty = StudySuite(tmp_path / "empty", llm=None)
    with pytest.raises(StudySuiteError):
        empty.start_interactive_presentation("")


def _answer_through(suite, item, *, choice_for=None):
    """يمشي في العرض كالمستخدم: شرائح المحتوى تمر، وأسئلة المحتوى تُجاب."""
    result = None
    while True:
        active = suite.active_presentation()
        if active is None:
            break
        view = suite.presentation_slide_view(active)
        if view["done"]:
            break
        if view["kind"] == "question":
            question = active["slides"][view["position"] - 1]["question"]
            choice = choice_for(question) if choice_for else suite._PRESENTATION_LETTERS[question["correct_index"]]
            result = suite.answer_presentation_slide(choice)
        else:
            result = suite.answer_presentation_slide("أ")
        if result.get("completed"):
            break
    return result


def test_answer_flow_grades_records_and_completes(tmp_path):
    suite, src = _suite(tmp_path)
    item = suite.start_interactive_presentation(src["id"], slide_count=3)
    result = _answer_through(suite, item)
    assert result is not None and result["graded"] is True and result["completed"] is True
    assert result["correct"] is True
    assert suite.active_presentation() is None, "مكتمل لا يظهر كعرض جارٍ"
    profile = suite.learner_profile()
    assert profile["topics"], "الإجابات وصلت لملف المتعلم فعليًا"
    reloaded = StudySuite(tmp_path, llm=None)
    assert all(p["completed"] for p in reloaded._rows("presentations"))


def test_wrong_answer_records_evidence_and_shows_correct_letter(tmp_path):
    suite, src = _suite(tmp_path)
    item = suite.start_interactive_presentation(src["id"], slide_count=3)
    first_question = next(s["question"] for s in item["slides"] if s["kind"] == "question")
    wrong = (first_question["correct_index"] + 1) % 4

    advanced = None
    while True:
        active = suite.active_presentation()
        view = suite.presentation_slide_view(active)
        if view["kind"] == "question":
            break
        advanced = suite.answer_presentation_slide("أ")
    result = suite.answer_presentation_slide(suite._PRESENTATION_LETTERS[wrong])
    assert result["correct"] is False
    assert result["correct_letter"] == suite._PRESENTATION_LETTERS[first_question["correct_index"]]
    topic = str(first_question.get("topic", "")) or "المفاهيم الأساسية"
    entry = next((t for t in suite.learner_profile()["topics"]
                  if t["topic"] == topic and t.get("weak")), None)
    assert entry is not None, "الخطأ سُجل كدليل ضعف في ملف المتعلم"


def test_invalid_choice_refused_honestly(tmp_path):
    suite, src = _suite(tmp_path)
    item = suite.start_interactive_presentation(src["id"], slide_count=3)
    while suite.presentation_slide_view(suite.active_presentation())["kind"] != "question":
        suite.answer_presentation_slide("أ")
    with pytest.raises(StudySuiteError):
        suite.answer_presentation_slide("ز")
    with pytest.raises(StudySuiteError):
        suite.answer_presentation_slide("9")
    assert suite.active_presentation()["position"] >= 1, "وصلنا لسؤال"
    answers = suite.active_presentation()["answers"]
    assert not answers, "رفض بلا تسجيل إجابة"


def test_numeric_choice_and_content_slide_advance(tmp_path):
    suite, src = _suite(tmp_path)
    item = suite.start_interactive_presentation(src["id"], slide_count=3)
    first = item["slides"][0]
    if first["kind"] == "content":
        out = suite.answer_presentation_slide("أ")
        assert out["graded"] is False and out["advanced"] is True
        assert suite.active_presentation()["position"] == 1
    else:
        question = first["question"]
        out = suite.answer_presentation_slide(str(question["correct_index"] + 1))
        assert out["graded"] is True and out["correct"] is True

def test_presentation_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    suite = ns["STUDY_SUITE"]
    src = suite.import_source("أحياء", BIOLOGY, subject="أحياء")

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("ابدأ عرض تفاعلي")
    assert log["launched"][-1][0] == "presentation_start" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "عرض تفاعلي" in text and "جاوب على العرض" in text

    presentation = suite.active_presentation()
    question = next(s["question"] for s in presentation["slides"] if s["kind"] == "question")
    assert run(f"جاوب على العرض: {suite._PRESENTATION_LETTERS[question['correct_index']]}")
    assert log["launched"][-1][0] == "presentation_answer" and not log["errors"]

    assert run("حالة العرض")
    assert log["launched"][-1][0] == "presentation_state" and not log["errors"]
    assert "الشريحة" in str(log["results"][-1][1])


def test_presentation_commands_refuse_honestly_without_data(tmp_path):
    ns, log = h.load(tmp_path, llm=None)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("ابدأ عرض تفاعلي")
    assert log["errors"] and "استورد ملفًا" in str(log["errors"][-1][1])
    assert run("جاوب على العرض: أ")
    assert log["errors"] and "مفيش عرض تفاعلي جاري" in str(log["errors"][-1][1])
