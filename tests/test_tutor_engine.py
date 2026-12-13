# -*- coding: utf-8 -*-
"""المرحلة ج — المعلّم الذكي: خطوات مُتحقَّقة، حماية التلميحات، وسجل إتقان موحد."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_tutor_engine import (TutorEngine, hint_leaks_answer,  # noqa: E402
                               normalize_answer_text, safe_eval, verify_expression)
from loky_study_suite import StudySuite  # noqa: E402
import loky_tutor_engine as tutor  # noqa: E402


def test_feature_identity():
    assert tutor.FEATURE_ID == "LOKY-161"
    assert "LOKY-161" in (tutor.__doc__ or "")


# ---------------------------------------------------------------- leak guard
def test_hint_leak_numeric_answer_in_any_digit_system():
    assert hint_leaks_answer("جرّب تضرب 12 في 3 وشوف", "42") == (False, "")
    leaked, reason = hint_leaks_answer("الناتج قريب من ٤٢", "42")
    assert leaked and "الرقم" in reason
    leaked_unit, _ = hint_leaks_answer("الطول الناتج 30 سم", "30 سم")
    assert leaked_unit


def test_hint_leak_text_and_word_coverage():
    leaked, _ = hint_leaks_answer("تذكير: الجلوكوز هو الناتج", "الجلوكوز")
    assert leaked
    leaked_words, reason = hint_leaks_answer("أولًا يتكون الجلوكوز ثم يتصاعد الأكسجين",
                                             "الجلوكوز والأكسجين")
    assert leaked_words and "الكلمات" in reason


def test_clean_hint_passes_and_empty_inputs_pass():
    assert hint_leaks_answer("قسّم الطرفين على 3 أولًا", "42") == (False, "")
    assert hint_leaks_answer("", "42") == (False, "")
    assert hint_leaks_answer("فكر قليلًا", "") == (False, "")


def test_normalization_unifies_arabic_variants():
    assert normalize_answer_text("الأكسجينَ") == normalize_answer_text("الاكسجين")
    assert normalize_answer_text("١٢٫٥") == normalize_answer_text("12.5")


# ---------------------------------------------------------------- arithmetic verification
def test_safe_eval_allows_arithmetic_and_rejects_names():
    assert safe_eval("12*3") == 36.0
    assert safe_eval("(2+3)**2") == 25.0
    with pytest.raises(Exception):
        safe_eval("__import__('os')")


def test_verify_expression_catches_wrong_arithmetic():
    ok = verify_expression("12*3", 36)
    assert ok["verified"] is True
    bad = verify_expression("12*3", 13)
    assert bad["verified"] is False and "لا تطابق" in bad["reason"]
    not_number = verify_expression("12*3", "ثلاثة")
    assert not_number["verified"] is False


def test_verify_expression_uses_sympy_when_available():
    pytest.importorskip("sympy")
    ok = verify_expression("sqrt(144)", 12)
    assert ok["verified"] is True and ok["engine"] == "sympy"


# ---------------------------------------------------------------- stepwise solver
class FakeLLM:
    def __init__(self, payload):
        self.payload = payload
        self.calls = []

    def __call__(self, messages, purpose="", max_tokens=0):
        self.calls.append(purpose)
        return self.payload


def _solver_payload():
    import json
    return json.dumps({
        "givens": ["طول المستطيل 12 سم", "العرض 3 سم"],
        "required": "المحيط",
        "steps": [
            {"explanation": "المحيط = 2 × (الطول + العرض)", "expression": "2*(12+3)", "result": 30},
            {"explanation": "الناتج بالسنتيمتر", "expression": "30*1", "result": 30},
        ],
        "answer": "30 سم",
        "hint": "اجمع الطول والعرض أولًا ثم اضرب في عدد الأضلاع المتناظرة",
    }, ensure_ascii=False)


def test_solve_stepwise_verified_happy_path(tmp_path):
    engine = TutorEngine(StudySuite(tmp_path), llm=FakeLLM(_solver_payload()))
    pack = engine.solve_stepwise("مستطيل طوله 12 وعرضه 3، احسب المحيط")
    assert pack["status"] == "ok"
    assert pack["givens"] and pack["required"] == "المحيط"
    assert pack["steps"][0]["verified"] is True
    assert pack["failed_steps"] == []
    assert pack["answer"] == "30 سم"
    assert not pack["hint_replaced"]


def test_solve_stepwise_flags_wrong_step_result(tmp_path):
    import json
    payload = json.dumps({
        "givens": [], "required": "x",
        "steps": [{"explanation": "خطأ مقصود", "expression": "3*4", "result": 13}],
        "answer": "13", "hint": "ابدأ بالضرب",
    }, ensure_ascii=False)
    engine = TutorEngine(StudySuite(tmp_path), llm=FakeLLM(payload))
    pack = engine.solve_stepwise("احسب 3 في 4")
    assert pack["status"] == "ok_with_failed_steps" and pack["failed_steps"] == [1]
    assert pack["steps"][0]["verified"] is False


def test_solve_stepwise_replaces_leaking_hint(tmp_path):
    import json
    payload = json.dumps({
        "givens": [], "required": "المحيط",
        "steps": [{"explanation": "حساب", "expression": "2*(12+3)", "result": 30}],
        "answer": "30 سم", "hint": "الناتج هو 30",
    }, ensure_ascii=False)
    engine = TutorEngine(StudySuite(tmp_path), llm=FakeLLM(payload))
    pack = engine.solve_stepwise("مستطيل 12 في 3")
    assert pack["hint_replaced"] is True and "30" not in pack["hint"]
    assert pack["hint"]


def test_solve_stepwise_without_model_is_honest(tmp_path):
    engine = TutorEngine(StudySuite(tmp_path), llm=None)
    pack = engine.solve_stepwise("مسألة")
    assert pack["status"] == "unavailable_needs_model" and pack["setup"]


def test_solve_stepwise_handles_garbage_model_output(tmp_path):
    engine = TutorEngine(StudySuite(tmp_path), llm=FakeLLM("مش JSON خالص"))
    pack = engine.solve_stepwise("مسألة")
    assert pack["status"] == "unparseable_model_output"


# ---------------------------------------------------------------- learner profile
def _suite(tmp_path):
    return StudySuite(tmp_path)


def test_mastery_counts_only_independent_answers(tmp_path):
    suite = _suite(tmp_path)
    suite.record_answer("النسب المئوية", "س1", "independent", True)
    suite.record_answer("النسب المئوية", "س2", "independent", False)
    suite.record_answer("النسب المئوية", "س3", "hinted", True)
    suite.record_answer("النسب المئوية", "س4", "revealed", True)
    profile = suite.learner_profile()
    topic = profile["topics"][0]
    assert topic["mastery"] == 50
    assert topic["attempts"] == 4 and topic["hinted"] == 1 and topic["revealed"] == 1
    assert topic["weak"] is True


def test_recurring_errors_are_grouped(tmp_path):
    suite = _suite(tmp_path)
    suite.record_answer("الكسور", "س1", "independent", False, error_type="قصور في القسمة")
    suite.record_answer("الكسور", "س2", "independent", False, error_type="قصور في القسمة")
    suite.record_answer("الكسور", "س3", "independent", False, error_type="إشارة سالبة")
    profile = suite.learner_profile()
    recurring = profile["topics"][0]["recurring_errors"]
    assert recurring[0] == {"type": "قصور في القسمة", "count": 2}


def test_error_becomes_due_flashcard(tmp_path):
    pytest.importorskip("fsrs")
    suite = _suite(tmp_path)
    card = suite.record_error_flashcard("المشتقات", "ما هي مشتقة x^2؟", "2x")
    assert card["source_name"].startswith("خطأ")
    assert card["fsrs"]["state"] == 1
    due = suite.list_flashcards(due_only=True)
    assert any(c["id"] == card["id"] for c in due)


def test_invalid_answer_state_rejected(tmp_path):
    suite = _suite(tmp_path)
    with pytest.raises(ValueError):
        suite.record_answer("هندسة", "س", "تقريبًا", True)
