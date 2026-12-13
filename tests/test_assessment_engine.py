# -*- coding: utf-8 -*-
"""اختبارات محرك التقييم والتدريب — فحص الأسئلة، الاختبار التكيفي، الروبرك، الشرح العكسي.

كل الاختبارات على كود التطبيق الحقيقي (محرك التقييم + StudySuite + موجّه الأوامر
عبر study_harness) — لا Mock للمحركات، ونموذج للاختبارات فقط.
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
from study_assessment_engine import (adaptive_topic_mix, build_error_drills,  # noqa: E402
                                     filter_valid_questions, grade_with_rubric,
                                     validate_question)


# ---------------------------------------------------------------- فحص جودة السؤال

def test_valid_mcq_passes_and_duplicates_are_rejected():
    good = {"type": "mcq", "question": "ما وحدة القوة؟", "options": ["نيوتن", "جول", "واط", "أمبير"],
            "correct_index": 0, "answer": "نيوتن"}
    assert validate_question(good) == (True, "")
    dup = dict(good, options=["نيوتن", "نيوتن", "واط", "أمبير"])
    ok, reason = validate_question(dup)
    assert not ok and "مكررة" in reason


def test_rejects_out_of_range_index_missing_answer_and_leaked_answer():
    assert not validate_question({"type": "mcq", "question": "سؤال ماذا؟",
                                  "options": ["أ", "ب", "ج", "د"], "correct_index": 7})[0]
    assert not validate_question({"type": "fill_blank", "question": "اكمل: الماء يتجمد عند",
                                  "answer": ""})[0]
    leaked = {"type": "mcq", "question": "وحدة القوة هي نيوتن فما رمزها الدولي؟",
              "options": ["N", "J", "W", "A"], "correct_index": 0, "answer": "نيوتن"}
    ok, reason = validate_question(leaked)
    assert not ok and "مسربة" in reason


def test_filter_valid_questions_reports_rejection_reasons():
    valid, rejected = filter_valid_questions([
        {"type": "mcq", "question": "ما وحدة القوة؟", "options": ["نيوتن", "جول", "واط", "أمبير"],
         "correct_index": 0, "answer": "نيوتن"},
        {"type": "true_false", "question": "الشمس نجم", "correct_boolean": True},
        {"type": "mcq", "question": "أي وحدة تستخدم لقياس القوة؟",
         "options": ["نيوتن", "نيوتن", "جول", "واط"], "correct_index": 0},
    ])
    assert len(valid) == 2 and len(rejected) == 1 and "مكررة" in rejected[0]


# ---------------------------------------------------------------- المزيج التكيفي

def _topics():
    return [
        {"topic": "ضعيف جدًا", "subject": "م", "mastery": 10, "weak": True,
         "independent_attempts": 5, "relearning": {"elo_ability": 30.0}},
        {"topic": "ضعيف", "subject": "م", "mastery": 40, "weak": True,
         "independent_attempts": 5, "relearning": {"elo_ability": 45.0}},
        {"topic": "متوسط", "subject": "م", "mastery": 60, "weak": False,
         "independent_attempts": 8, "relearning": {"elo_ability": 60.0}},
        {"topic": "بلا بيانات", "subject": "م", "mastery": 0, "weak": True,
         "independent_attempts": 0, "relearning": {}},
    ]


def test_adaptive_mix_gives_majority_to_weak_topics_and_orders_by_ability():
    mix = adaptive_topic_mix(_topics(), 10)
    assert mix and all(a["questions"] == 1 for a in mix)
    weak_count = sum(1 for a in mix if a["topic"] in ("ضعيف جدًا", "ضعيف"))
    assert weak_count >= 6, "60% من الأسئلة لنقاط الضعف"
    first = mix[0]
    assert first["topic"] == "ضعيف جدًا", "الأضعف قدرة أولًا"
    assert first["target_difficulty"] >= 30.0, "هدف أصعب قليلًا من القدرة الحالية"
    assert all(a["topic"] != "بلا بيانات" for a in mix), "موضوع بلا محاولات لا يدخل المزيج"


def test_adaptive_mix_returns_empty_without_evidence():
    assert adaptive_topic_mix([{"topic": "x", "weak": True, "independent_attempts": 0}], 5) == []
    assert adaptive_topic_mix([], 5) == []


# ---------------------------------------------------------------- الروبرك

def test_rubric_grading_covers_criteria_and_stays_honest():
    rubric = [
        {"criterion": "ذكر القانون", "keywords": ["القوة", "الكتلة", "التسارع"], "points": 2},
        {"criterion": "الحساب", "keywords": ["12"], "points": 1},
    ]
    result = grade_with_rubric("القوة تساوي الكتلة في التسارع، فالناتج 12", rubric)
    assert result["percent"] == 100.0
    assert result["mechanical"] is True
    assert "مراجعة" in result["note"], "الدرجة تُعلن أنها ميكانيكية بحاجة لمراجعة"
    partial = grade_with_rubric("القوة مهمة", rubric)
    assert 0 < partial["percent"] < 100
    assert any(c["missing"] for c in partial["criteria"])


# ---------------------------------------------------------------- تمارين الأنماط

def test_error_drills_built_from_recurring_patterns():
    topics = [{"topic": "المشتقات", "recurring_errors": [{"type": "mcq", "count": 3}]},
              {"topic": "نادر", "recurring_errors": [{"type": "true_false", "count": 1}]}]
    cards = [{"kind": "error", "topic": "المشتقات", "error_type": "mcq",
              "question": "ما مشتقة x²؟", "answer": "2x"},
             {"kind": "error", "topic": "المشتقات", "error_type": "mcq",
              "question": "مشتقة sin؟", "answer": "cos"},
             {"kind": "error", "topic": "المشتقات", "error_type": "true_false",
              "question": "سؤال نادر", "answer": "صح"}]
    drills = build_error_drills(topics, cards)
    assert all(d["error_type"] == "mcq" for d in drills), "النمط النادر (تكرار واحد) لا يُدرَّب"
    assert len(drills) == 2 and all(d["question"] for d in drills)


# ---------------------------------------------------------------- المسار الحقيقي: اختبار تكيفي كامل

RICH_PHYSICS = ("القوة هي مؤثر يغير حركة الجسم أو يميل إلى تغييرها. "
                "وحدة قياس القوة في النظام الدولي هي النيوتن. "
                "الكتلة مقدار مادة الجسم وتقاس بالكيلوجرام ولا تتغير بتغير المكان. "
                "التسارع هو معدل تغير السرعة بالنسبة للزمن ويقاس بالمتر لكل ثانية مربعة. "
                "القوة تساوي الكتلة مضروبة في التسارع حسب قانون نيوتن الثاني. "
                "وزن الجسم قوة ناتجة من جذب الأرض للجسم نحو مركزها. "
                "الاحتكاك قوة تعاكس حركة الأجسام المتماسكة بعضها ببعض. "
                "الزخم هو حاصل ضرب الكتلة في سرعة الجسم وينحفظ في الأنظمة المعزولة. ")


def test_adaptive_quiz_real_path_tags_targets_and_validates(tmp_path):
    suite = StudySuite(tmp_path)
    source = suite.import_source("فيزياء", RICH_PHYSICS, subject="فيزياء")
    suite.generate_flashcards(source["id"], count=4)
    for _ in range(3):
        suite.record_answer("القوة", "س", "independent", False, subject="فيزياء")
    quiz = suite.create_adaptive_quiz(count=6)
    assert quiz["kind"] == "adaptive" and quiz["questions"]
    assert any(q.get("target_difficulty") for q in quiz["questions"])
    assert all(validate_question(q)[0] for q in quiz["questions"]), "كل سؤال معروض عدّى فحص الجودة"
    assert quiz["plan_note"]


def test_adaptive_quiz_without_evidence_is_honest(tmp_path):
    suite = StudySuite(tmp_path)
    with pytest.raises(Exception, match="تشخيصي"):
        suite.create_adaptive_quiz(count=5)


def test_generate_quiz_rejects_bad_questions_with_reasons(tmp_path):
    suite = StudySuite(tmp_path)
    source = suite.import_source("أحياء", "المايتوكوندريا تنتج الطاقة في شكل ATP. "
                                 "النواة تحفظ المادة الوراثية وتوجه أنشطة الخلية. "
                                 "الرايبوسوم يبني البروتينات حسب تعليمات الحمض النووي. "
                                 "الغشاء البلازمي يتحكم في دخول المواد وخروجها من الخلية. "
                                 "البلاستيدات الخضراء تصنع الغذاء بالتمثيل الضوئي. ",
                                 subject="أحياء")
    quiz = suite.generate_quiz(source["id"], count=6, quiz_kind="diagnostic")
    assert quiz["questions"], "الأسئلة السليمة تُعرض"
    assert isinstance(quiz.get("rejected_questions"), list)


# ---------------------------------------------------------------- الشرح العكسي (Teach-back)

TEACHBACK_MODEL = {
    "givens": ["كتلة 3 كجم", "تسارع 4 م/ث²"], "required": "القوة",
    "steps": [
        {"explanation": "احسب القوة بضرب الكتلة في التسارع", "expression": "3*4", "result": 12},
        {"explanation": "الناتج بوحدة نيوتن", "expression": "12*1", "result": 12},
    ],
    "answer": "القوة = 12 نيوتن", "hint": "القوة حاصل ضرب كميتين معطاتين.",
}


def _fake_llm():
    def fake_llm(messages, purpose="", max_tokens=0, **kw):
        return "```json\n" + json.dumps(TEACHBACK_MODEL, ensure_ascii=False) + "\n```"
    return fake_llm


def test_teachback_requires_completed_session_and_records_mastery(tmp_path):
    suite = StudySuite(tmp_path, llm=_fake_llm())
    suite.start_tutor_session("جسم كتلته 3 كجم يتسارع 4 م/ث². ما القوة؟")
    with pytest.raises(Exception, match="خلّص"):
        suite.tutor_teachback("القوة تساوي 12 نيوتن")
    while True:
        reply = suite.tutor_answer("12")
        if reply["status"] == "completed":
            break
    weak = suite.tutor_teachback("حلوينها بالحساب وطلع الرقم")
    assert "❌" in weak["messages"][-1]["content"], "شرح بلا ناتج ومصطلحات = ناقص"
    good = suite.tutor_teachback("ضربنا الكتلة في التسارع فطلعت القوة 12 بوحدة نيوتن")
    assert "✅" in good["messages"][-1]["content"]
    assert "ميكانيكي" in good["messages"][-1]["content"], "صدق الفحص معلن"
    topic = next(t for t in suite.learner_profile()["topics"] if "شرح عكسي" in t["topic"])
    assert topic["attempts"] == 2 and topic["independent_attempts"] == 2
    assert topic["mastery"] == 50, "الشرح الناقص لا يُحتسب إتقانًا (نجاح واحد من اثنتين)"
    assert any(c.get("kind") == "error" and c.get("error_type") == "teachback"
               for c in suite.list_flashcards()), "الشرح الناقص أبطاقة مراجعة"


def test_misconception_risk_appears_after_repeated_pattern(tmp_path):
    suite = StudySuite(tmp_path)
    for _ in range(4):
        suite.record_answer("المشتقات", "س", "independent", False, subject="رياضيات",
                            error_type="mcq")
    topic = next(t for t in suite.learner_profile()["topics"] if t["topic"] == "المشتقات")
    assert topic["misconception_risk"] and topic["misconception_risk"]["count"] >= 3


# ---------------------------------------------------------------- المسار الحقيقي عبر موجّه الأوامر

def test_adaptive_quiz_and_drills_reach_real_engine_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns['attachments_ref']()[:] = []
    suite = ns["STUDY_SUITE"]
    source = suite.import_source("فيزياء", RICH_PHYSICS, subject="فيزياء")
    suite.generate_flashcards(source["id"], count=4)
    for _ in range(3):
        suite.record_answer("القوة", "س", "independent", False, subject="فيزياء")

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command), log

    consumed, _ = run("اختبار تكيفي 5 أسئلة")
    assert consumed and log["launched"][-1][0] == "adaptive_quiz"
    text = str(log["results"][-1][1])
    assert "اختبار تكيفي" in text and "إجابات الاختبار" in text
    assert any(q["kind"] == "adaptive" for q in suite.list_quizzes()) if hasattr(suite, "list_quizzes") else True

    consumed, _ = run("دربني على أخطائي")
    assert consumed and log["launched"][-1][0] == "error_drills"
    assert "تدريب" in str(log["results"][-1][1])


def test_teachback_command_reaches_real_engine_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=_fake_llm())
    ns['attachments_ref']()[:] = []
    suite = ns["STUDY_SUITE"]
    suite.start_tutor_session("جسم كتلته 3 كجم يتسارع 4 م/ث². ما القوة؟")
    while True:
        reply = suite.tutor_answer("12")
        if reply["status"] == "completed":
            break

    for key in ("launched", "results", "errors", "chat"):
        log[key].clear()
    consumed = ns["handle_media_study_command"]("أشرح: ضربنا الكتلة في التسارع فطلعت القوة 12 نيوتن")
    assert consumed and log["launched"][-1][0] == "teachback"
    text = str(log["results"][-1][1])
    assert "شرحك" in text
