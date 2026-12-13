# -*- coding: utf-8 -*-
"""اختبارات نوعي سؤال الترتيب والتوصيل (قسم 7 من المواصفة — أنواع أسئلة جديدة).

كل شيء على كود التطبيق الحقيقي عبر StudySuite وموجّه الأوامر (study_harness)
— نموذج للاختبارات فقط، والمحرك والمدقق والمخزن حقيقيان.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402
from study_assessment_engine import validate_question  # noqa: E402

PHYSICS = ("قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع ووحدتها النيوتن. "
           "الكتلة مقدار مادة الجسم وتقاس بالكيلوجرام. التسارع معدل تغير السرعة بالنسبة للزمن. "
           "الاحتكاك قوة تعاكس حركة الأجسام المتماسكة. وزن الجسم قوة جذب الأرض له. " * 2)

ORDERING_Q = {
    "type": "ordering",
    "question": "رتّب خطوات حل المسألة من الأولى للأخيرة",
    "items": ["اكتب المعطيات", "طبّق القانون", "احسب الناتج", "راجع الوحدات"],
    "explanation": "المعطيات قبل القانون قبل الحساب.",
    "topic": "حل المسائل",
}
MATCHING_Q = {
    "type": "matching",
    "question": "وصّل كل مقدار الفيزيائي بوحدته",
    "pairs": [
        {"left": "القوة", "right": "نيوتن"},
        {"left": "الكتلة", "right": "كيلوجرام"},
        {"left": "السرعة", "right": "متر/ثانية"},
    ],
    "explanation": "كل مقدار له وحدته.",
    "topic": "الوحدات",
}


def _fake_llm():
    def fake_llm(messages, purpose="", max_tokens=0, **kw):
        return "```json\n" + json.dumps([ORDERING_Q, MATCHING_Q], ensure_ascii=False) + "\n```"
    return fake_llm


def _quiz(tmp_path):
    suite = StudySuite(tmp_path, llm=_fake_llm())
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    quiz = suite.generate_quiz(src["id"], count=2, question_types=["ordering", "matching"])
    return suite, quiz


# ---------------------------------------------------------------- فحص الجودة
def test_validate_question_accepts_well_formed_ordering_and_matching():
    ok_order, _ = validate_question(dict(ORDERING_Q, display_order=[2, 0, 1, 3]))
    assert ok_order
    ok_match, _ = validate_question({
        "type": "matching", "question": "وصّل كل مقدار بوحدته",
        "lefts": ["القوة", "الكتلة", "السرعة"], "rights": ["كيلوجرام", "نيوتن", "متر/ثانية"],
        "correct_right_indices": [1, 0, 2]})
    assert ok_match


def test_validate_question_rejects_broken_ordering_and_matching():
    bad_order = dict(ORDERING_Q, display_order=[0, 0, 1, 3])
    ok, reason = validate_question(bad_order)
    assert not ok and "ترتيب العرض" in reason
    dup = dict(ORDERING_Q, items=["أ", "أ", "ب"])
    ok, reason = validate_question(dup)
    assert not ok and "مكررة" in reason
    bad_match = {"type": "matching", "question": "وصّل كل مقدار بوحدته الصحيحة",
                 "lefts": ["أ", "ب", "ج"], "rights": ["1", "2", "3"],
                 "correct_right_indices": [0, 0, 1]}
    ok, reason = validate_question(bad_match)
    assert not ok and "خريطة التوصيل" in reason


# ---------------------------------------------------------------- التوليد
def test_generate_quiz_builds_ordering_and_matching_with_deterministic_display(tmp_path):
    suite, quiz = _quiz(tmp_path)
    types = [q["type"] for q in quiz["questions"]]
    assert "ordering" in types and "matching" in types
    ordering = next(q for q in quiz["questions"] if q["type"] == "ordering")
    assert len(ordering["items"]) == 4 and sorted(ordering["display_order"]) == [0, 1, 2, 3]
    assert set(ordering["items"]) == set(ORDERING_Q["items"])
    assert ordering["answer"] == " ثم ".join(ORDERING_Q["items"])
    matching = next(q for q in quiz["questions"] if q["type"] == "matching")
    assert len(matching["lefts"]) == 3 and len(matching["rights"]) == 3
    assert set(matching["rights"]) == {p["right"] for p in MATCHING_Q["pairs"]}
    assert sorted(matching["correct_right_indices"]) == [0, 1, 2]
    quiz2 = StudySuite(tmp_path, llm=_fake_llm()).generate_quiz(
        suite.list_sources()[0]["id"], count=2, question_types=["ordering", "matching"])
    o2 = next(q for q in quiz2["questions"] if q["type"] == "ordering")
    assert o2["display_order"] == ordering["display_order"], "الترتيب العرضي حتمي بنص السؤال"


def test_grade_ordering_accepts_correct_sequence_and_rejects_wrong(tmp_path):
    suite, quiz = _quiz(tmp_path)
    ordering = next(q for q in quiz["questions"] if q["type"] == "ordering")
    idx = next(i for i, q in enumerate(quiz["questions"]) if q["type"] == "ordering")
    display = ordering["display_order"]
    correct_seq = [display.index(i) for i in range(len(display))]
    wrong_seq = correct_seq[1:] + correct_seq[:1]
    answers = [None] * len(quiz["questions"])
    answers[idx] = correct_seq
    grade = suite.grade_quiz(quiz["id"], answers)
    row = next(d for d in grade["details"] if d["question"] == ordering["question"])
    assert row["correct"] is True
    answers2 = [None] * len(quiz["questions"])
    answers2[idx] = wrong_seq
    grade2 = suite.grade_quiz(quiz["id"], answers2)
    row2 = next(d for d in grade2["details"] if d["question"] == ordering["question"])
    assert row2["correct"] is False and "ثم" in row2["correct_answer"]


def test_grade_matching_accepts_correct_mapping_and_rejects_wrong(tmp_path):
    suite, quiz = _quiz(tmp_path)
    matching = next(q for q in quiz["questions"] if q["type"] == "matching")
    idx = next(i for i, q in enumerate(quiz["questions"]) if q["type"] == "matching")
    correct_map = list(matching["correct_right_indices"])
    answers = [None] * len(quiz["questions"])
    answers[idx] = correct_map
    grade = suite.grade_quiz(quiz["id"], answers)
    row = next(d for d in grade["details"] if d["question"] == matching["question"])
    assert row["correct"] is True and "→" in row["correct_answer"]
    answers2 = [None] * len(quiz["questions"])
    answers2[idx] = correct_map[1:] + correct_map[:1]
    grade2 = suite.grade_quiz(quiz["id"], answers2)
    row2 = next(d for d in grade2["details"] if d["question"] == matching["question"])
    assert row2["correct"] is False


def test_grade_accepts_string_submission_like_the_command_parser(tmp_path):
    suite, quiz = _quiz(tmp_path)
    ordering = next(q for q in quiz["questions"] if q["type"] == "ordering")
    display = ordering["display_order"]
    correct_seq = [display.index(i) for i in range(len(display))]
    as_string = "+".join(str(x + 1) for x in correct_seq)
    idx = next(i for i, q in enumerate(quiz["questions"]) if q["type"] == "ordering")
    answers = [None] * len(quiz["questions"])
    answers[idx] = as_string
    grade = suite.grade_quiz(quiz["id"], answers)
    row = next(d for d in grade["details"] if d["question"] == ordering["question"])
    assert row["correct"] is True, "نفس صيغة موجّه الأوامر (3+1+2) تُقبل في المحرك"


def test_exam_sheet_renders_ordering_items_and_matching_columns(tmp_path):
    suite, quiz = _quiz(tmp_path)
    path = suite.export_exam_sheet(tmp_path / "sheet.txt", quiz_id=quiz["id"])
    text = path.read_text(encoding="utf-8")
    ordering = next(q for q in quiz["questions"] if q["type"] == "ordering")
    assert "رتّب البنود التالية" in text
    for pos, item_index in enumerate(ordering["display_order"], 1):
        assert f"{pos}) {ordering['items'][item_index]}" in text, "بنود العرض بترتيبها المبذور"
    assert "وصّل كل عنصر" in text and "العمود الثاني" in text
    answer_part = text.split("\f", 1)[1]
    assert " ثم ".join(ordering["items"]) in answer_part
    matching = next(q for q in quiz["questions"] if q["type"] == "matching")
    assert f"{matching['lefts'][0]} → " in answer_part


# ---------------------------------------------------------------- المسار الحقيقي
def test_ordering_and_matching_reach_real_router_preview_and_grading(tmp_path):
    ns, log = h.load(tmp_path, llm=_fake_llm())

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    suite = ns["STUDY_SUITE"]
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    assert run("اعمل امتحان متنوع 5 أسئلة")
    assert log["launched"][-1][0] == "exam" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "[ترتيب]" in text and "[توصيل]" in text
    assert "مثل 3+1+2" in text
    quiz_id = text.split("`")[1]
    quiz = next(q for q in suite._rows("quizzes") if q["id"] == quiz_id)
    answers = [None] * len(quiz["questions"])
    for i, q in enumerate(quiz["questions"]):
        if q["type"] == "ordering":
            answers[i] = "+".join(str(q["display_order"].index(j) + 1) for j in range(len(q["display_order"])))
        elif q["type"] == "matching":
            answers[i] = "+".join(str(d + 1) for d in q["correct_right_indices"])
    payload = "; ".join(f"{k + 1}={v}" for k, v in enumerate(answers) if v)
    assert run(f"صحح الاختبار {quiz_id}: {payload}")
    assert "نتيجة الاختبار" in str(log["results"][-1][1]) and not log["errors"]
