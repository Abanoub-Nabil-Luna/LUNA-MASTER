# -*- coding: utf-8 -*-
"""اختبارات نواة وضع المعلم: ورقة امتحان قابلة للطباعة مع نموذج إجابة منفصل.

الورقة من اختبارات موجودة فعلًا (لا اختراع)، ونموذج الإجابة بعد فاصل صفحة،
والمسار الحقيقي عبر موجّه الأوامر والعامل الخلفي (study_harness).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402

PHYSICS = ("قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع ووحدتها النيوتن. "
           "الكتلة مقدار مادة الجسم وتقاس بالكيلوجرام. التسارع معدل تغير السرعة بالنسبة للزمن. "
           "الاحتكاك قوة تعاكس حركة الأجسام المتماسكة. وزن الجسم قوة جذب الأرض له. " * 2)


def _suite_with_quiz(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    source = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    quiz = suite.generate_quiz(source["id"], count=6,
                               question_types=["mcq", "true_false", "fill_blank"])
    return suite, quiz


# ---------------------------------------------------------------- المحرك

def test_exam_sheet_renders_questions_and_separate_key(tmp_path):
    suite, quiz = _suite_with_quiz(tmp_path)
    path = suite.export_exam_sheet(tmp_path / "exam.txt", quiz["id"], minutes=30)
    text = path.read_text(encoding="utf-8")
    header, _, key = text.partition("\f")
    assert "ورقة امتحان — فيزياء" in header and "الزمن: 30 دقيقة" in header
    for question in quiz["questions"]:
        assert question["question"][:60] in header, "كل سؤال يظهر في ورقة الطالب"
    assert "نموذج الإجابة" in key and "للمعلم" in key, "نموذج الإجابة بعد فاصل الصفحة"
    for question in quiz["questions"]:
        assert question["question"][:60] not in key or question["type"] != "mcq"
    mcq = next(q for q in quiz["questions"] if q["type"] == "mcq")
    expected = "أبجد"[mcq["correct_index"]]
    assert f"{expected})" in key, "إجابة الاختيار من متعدد موسومة بحرفها في النموذج"


def test_exam_sheet_mcq_options_labeled_in_student_part(tmp_path):
    suite, quiz = _suite_with_quiz(tmp_path)
    path = suite.export_exam_sheet(tmp_path / "exam.txt", quiz["id"])
    header = path.read_text(encoding="utf-8").partition("\f")[0]
    mcq = next(q for q in quiz["questions"] if q["type"] == "mcq")
    for label, option in zip("أبجد", mcq["options"]):
        assert f"{label}) {option}" in header


def test_exam_sheet_true_false_key_is_arabic(tmp_path):
    suite, quiz = _suite_with_quiz(tmp_path)
    path = suite.export_exam_sheet(tmp_path / "exam.txt", quiz["id"])
    key = path.read_text(encoding="utf-8").partition("\f")[2]
    tf = next(q for q in quiz["questions"] if q["type"] == "true_false")
    expected = "صح" if tf.get("correct_boolean") else "خطأ"
    assert expected in key


def test_exam_sheet_latest_quiz_without_id(tmp_path):
    suite, quiz = _suite_with_quiz(tmp_path)
    path = suite.export_exam_sheet(tmp_path / "exam.txt")
    text = path.read_text(encoding="utf-8")
    assert quiz["questions"][0]["question"][:40] in text


def test_exam_sheet_without_quizzes_refuses_honestly(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    with pytest.raises(Exception, match="مفيش اختبار"):
        suite.export_exam_sheet(tmp_path / "exam.txt")


def test_exam_sheet_unknown_id_refuses_honestly(tmp_path):
    suite, _ = _suite_with_quiz(tmp_path)
    with pytest.raises(Exception, match="مفيش اختبار"):
        suite.export_exam_sheet(tmp_path / "exam.txt", "nope00000000")


def test_exam_sheet_no_personal_data_in_sheet(tmp_path):
    suite, quiz = _suite_with_quiz(tmp_path)
    suite.record_answer("الزخم", "سؤال تجريبي", "independent", True, subject="فيزياء")
    path = suite.export_exam_sheet(tmp_path / "exam.txt", quiz["id"])
    text = path.read_text(encoding="utf-8")
    assert "learner" not in text and "raw_attempts" not in text


# ---------------------------------------------------------------- المسار الحقيقي

def test_exam_sheet_command_reaches_real_engine_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns["attachments_ref"]()[:] = []
    suite = ns["STUDY_SUITE"]
    source = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    suite.generate_quiz(source["id"], count=5, question_types=["mcq", "true_false"])

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("ورقة امتحان آخر اختبار")
    assert log["launched"][-1][0] == "exam_sheet" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "ورقة امتحان" in text and "نموذج" in text
    written = sorted(Path(tmp_path).rglob("exam_*.txt"))
    assert written, "ملف الورقة كُتب فعليًا على القرص"
    content = written[-1].read_text(encoding="utf-8")
    assert "ورقة امتحان — فيزياء" in content and "\f" in content

    quiz_id = suite._rows("quizzes")[-1]["id"]
    assert run(f"ورقة امتحان {quiz_id}")
    assert log["launched"][-1][0] == "exam_sheet" and not log["errors"]
