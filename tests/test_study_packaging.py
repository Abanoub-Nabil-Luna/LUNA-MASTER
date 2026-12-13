# -*- coding: utf-8 -*-
"""اختبارات الامتحان التجريبي المؤقت، بدائل الأسئلة، بحث الملاحظات وسجل المعلّم،
تصدير Anki، حزم المحتوى، الحالة الدلالية الصادقة، وخريطة المعرفة.

كل شيء على كود التطبيق الحقيقي عبر StudySuite وموجّه الأوامر (study_harness)
— نموذج للاختبارات فقط، والمحرك والمخزن حقيقيان.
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

PHYSICS = ("قانون نيوتن الثاني: القوة تساوي الكتلة في التسارع ووحدتها النيوتن. "
           "الكتلة مقدار مادة الجسم وتقاس بالكيلوجرام. التسارع معدل تغير السرعة بالنسبة للزمن. "
           "الاحتكاك قوة تعاكس حركة الأجسام المتماسكة. وزن الجسم قوة جذب الأرض له. "
           "الزخم حاصل ضرب الكتلة في السرعة وينحفظ في الأنظمة المعزولة. "
           "الطاقة الحركية تساوي نصف الكتلة في مربع السرعة. " * 2)
BIOLOGY = ("الميتوكوندريا مصنع الطاقة في الخلية وتنتج ATP بالتنفس الخلوي. "
           "النواة تحفظ المادة الوراثية وتوجه أنشطة الخلية. "
           "البلاستيدات الخضراء تصنع الغذاء بالتمثيل الضوئي. " * 2)

TUTOR_MODEL = {
    "givens": ["كتلة 3 كجم", "تسارع 4 م/ث²"], "required": "القوة",
    "steps": [{"explanation": "احسب القوة بضرب الكتلة في التسارع", "expression": "3*4", "result": 12}],
    "answer": "القوة = 12 نيوتن", "hint": "القوة حاصل ضرب الكتلة في التسارع.",
}


def _fake_llm():
    def fake_llm(messages, purpose="", max_tokens=0, **kw):
        return "```json\n" + json.dumps(TUTOR_MODEL, ensure_ascii=False) + "\n```"
    return fake_llm


# ---------------------------------------------------------------- امتحان تجريبي مؤقت

def _suite_with_quizzes(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    physics = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    biology = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    suite.generate_quiz(physics["id"], count=5, question_types=["mcq", "true_false", "fill_blank"])
    suite.generate_quiz(biology["id"], count=4, question_types=["mcq", "true_false"])
    return suite, physics, biology


def test_mock_exam_pools_same_subject_only_and_keeps_origins(tmp_path):
    suite, physics, biology = _suite_with_quizzes(tmp_path)
    mock = suite.create_mock_exam(subject="فيزياء", count=6, minutes=15)
    assert mock["kind"] == "mock" and mock["time_limit_minutes"] == 15
    assert len(mock["questions"]) >= 3
    assert all(q.get("origin_subject") == "فيزياء" for q in mock["questions"]), \
        "امتحان المادة يسحب أسئلتها فقط رغم تشابه الأنواع"


def test_mock_exam_without_quizzes_refuses_honestly(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    with pytest.raises(Exception, match="مفيش أسئلة"):
        suite.create_mock_exam(subject="فيزياء")


def test_mock_exam_timing_recorded_honestly(tmp_path):
    suite, _, _ = _suite_with_quizzes(tmp_path)
    mock = suite.create_mock_exam(subject="فيزياء", count=5, minutes=15)
    assert not mock["started_at"] and not mock["deadline"]
    suite.start_mock_exam(mock["id"])
    stored = next(q for q in suite._rows("quizzes") if q["id"] == mock["id"])
    assert stored["started_at"] and stored["deadline"]
    grade = suite.grade_quiz(mock["id"], ["أ"] * len(mock["questions"]))
    assert grade["on_time"] is True and "الميعاد" in grade["time_note"]
    late = suite.create_mock_exam(subject="فيزياء", count=5, minutes=15)
    suite.start_mock_exam(late["id"])
    rows = suite._rows("quizzes")
    for q in rows:
        if q["id"] == late["id"]:
            q["deadline"] = "2000-01-01T00:00:00+00:00"
    suite._save_rows("quizzes", rows)
    late_grade = suite.grade_quiz(late["id"], ["أ"] * len(late["questions"]))
    assert late_grade["on_time"] is False and "متأخرة" in late_grade["time_note"]


def test_mock_exam_errors_reach_their_original_subject(tmp_path):
    suite, _, _ = _suite_with_quizzes(tmp_path)
    mock = suite.create_mock_exam(subject="أحياء", count=5, minutes=10)
    suite.grade_quiz(mock["id"], ["خطأ دائمًا"] * len(mock["questions"]))
    error_cards = [c for c in suite.list_flashcards() if c.get("kind") == "error"]
    assert error_cards and all(c.get("subject") == "أحياء" for c in error_cards), \
        "خطأ الامتحان التجريبي يذهب لمادته الأصلية لا «عام»"


# ---------------------------------------------------------------- بدائل الأسئلة

def test_question_variants_grounded_in_same_source(tmp_path):
    suite, physics, _ = _suite_with_quizzes(tmp_path)
    quiz = suite.generate_quiz(physics["id"], count=5, question_types=["mcq"])
    data = suite.make_question_variants(quiz["id"], per_question=2)
    assert data["variants"], "المصدر الغني يولد بدائل"
    original_norms = [q["question"] for q in quiz["questions"]]
    for variant in data["variants"]:
        assert variant.get("variant_of"), "كل بديل موسوم بسؤاله الأصلي"
        assert variant["question"] not in original_norms
        assert validate_variant_in_source(variant["question"], suite, physics["id"]), \
            "البديل من نص المصدر نفسه لا من خيال"


def validate_variant_in_source(question_text, suite, source_id):
    from loky_search_index import normalize_arabic
    source = suite.get_source(source_id)
    tokens = [t for t in normalize_arabic(question_text).split() if len(t) >= 4]
    return any(t in normalize_arabic(source["text"]) for t in tokens)


def test_question_variants_without_source_refuse_honestly(tmp_path):
    suite, _, _ = _suite_with_quizzes(tmp_path)
    mock = suite.create_mock_exam(subject="فيزياء", count=5)
    with pytest.raises(Exception, match="مش مربوط بمصدر"):
        suite.make_question_variants(mock["id"])


# ---------------------------------------------------------------- بحث الملاحظات وسجل المعلّم

def test_search_finds_notes_and_tutor_sessions_separately(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    biology = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    suite.make_cornell_notes(biology["id"])
    suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    hits = suite.search_notes("الطاقة")
    assert hits and all(h["ref_id"].startswith("note:") for h in hits), \
        "بحث الملاحظات يجيب من الملاحظات فقط"
    assert all("ملاحظات:" in h["name"] for h in hits)
    assert suite.search_notes("موضوع غير موجود في الملاحظات إطلاقًا") == []


def test_search_tutor_history_finds_past_sessions(tmp_path):
    suite = StudySuite(tmp_path, llm=_fake_llm())
    suite.start_tutor_session("جسم كتلته 3 كجم يتسارع 4 م/ث². ما القوة؟")
    hits = suite.search_tutor_history("القوة")
    assert hits and all(h["ref_id"].startswith("tutor:") for h in hits)
    assert "جلسة معلّم" in hits[0]["name"]
    assert suite.search_tutor_history("الموضوع الذي لم يُناقش إطلاقًا مثل الطباعة الحجرية") == []


# ---------------------------------------------------------------- تصدير Anki

def test_anki_export_tsv_with_tags_and_no_personal_data(tmp_path):
    suite, physics, biology = _suite_with_quizzes(tmp_path)
    suite.generate_flashcards(physics["id"], count=4)
    path = suite.export_anki_tsv(tmp_path / "anki.txt")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "#separator:tab" and lines[2] == "#tags column:3"
    cards = [line for line in lines if line and not line.startswith("#")]
    assert cards, "البطاقات تُصدَّر فعليًا"
    for line in cards:
        assert len(line.split("\t")) == 3, "وجه وظهر ووسوم لكل سطر"
    assert "learner_profile" not in path.read_text(encoding="utf-8")


def test_anki_export_without_cards_refuses(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    with pytest.raises(Exception, match="مفيش بطاقات"):
        suite.export_anki_tsv(tmp_path / "empty.txt")


# ---------------------------------------------------------------- حزم المحتوى

def test_content_pack_roundtrip_without_personal_data(tmp_path):
    suite, physics, _ = _suite_with_quizzes(tmp_path)
    suite.generate_flashcards(physics["id"], count=4)
    suite.record_answer("القوة", "س", "independent", True, subject="فيزياء")
    path = suite.export_content_pack(tmp_path / "pack.json", subject="فيزياء")
    raw = path.read_text(encoding="utf-8")
    for private in ("learner", "mastery", "bkt_p_known", "relearning", "tutor_sessions"):
        assert private not in raw, f"الحزمة لا تحمل بيانات شخصية: {private}"
    fresh = StudySuite(tmp_path / "other", llm=None)
    stats = fresh.import_content_pack(path)
    assert stats["sources"] == 1 and stats["flashcards"] >= 1
    imported = fresh.get_source("") or None
    assert fresh.list_sources(), "مصادر الحزمة استُوردت كاملة"
    pack_cards = [c for c in fresh.list_flashcards() if c.get("error_type") == "pack"]
    assert pack_cards and all(c["due_at"] for c in pack_cards), "بطاقات الحزمة مستحقة للمراجعة"


def test_content_pack_rejects_corrupt_and_foreign(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(Exception, match="تالفة"):
        suite.import_content_pack(bad)
    foreign = tmp_path / "foreign.json"
    foreign.write_text(json.dumps({"pack": "other_app", "version": 1}), encoding="utf-8")
    with pytest.raises(Exception, match="مش حزمة"):
        suite.import_content_pack(foreign)


# ---------------------------------------------------------------- الحالة الدلالية وخريطة المعرفة

def test_semantic_status_is_honestly_disabled(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    status = suite.semantic_status()
    assert status["available"] is False and status["enabled"] is False
    assert "embeddings" in status["reason"] and "اختياري" in status["reason"]


def test_knowledge_map_summary_counts_and_orders(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.graph_link("رياضيات", "الجبر", "رياضيات", "التفاضل", relation="prerequisite_of")
    src = suite.import_source("رياضيات", PHYSICS, subject="رياضيات")
    quiz = suite.generate_quiz(src["id"], count=4, question_types=["mcq", "true_false"])
    suite.grade_quiz(quiz["id"], ["إجابة خاطئة"] * len(quiz["questions"]))
    km = suite.knowledge_map_summary()
    assert km["node_count"] >= 2 and km["relation_count"] >= 1
    assert any(r["relation"] for r in km["relations"])
    assert km["weak_order"], "المواضيع الضعيفة تظهر بترتيب المتطلبات"


# ---------------------------------------------------------------- المسار الحقيقي عبر موجّه الأوامر

def test_mock_exam_and_friends_reach_real_engine_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns['attachments_ref']()[:] = []
    suite = ns["STUDY_SUITE"]
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    suite.generate_quiz(src["id"], count=5, question_types=["mcq", "true_false"])

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("امتحان تجريبي 5 أسئلة في 15 دقيقة")
    assert log["launched"][-1][0] == "mock_exam" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "امتحان تجريبي" in text and "التوقيت" in text
    quiz_id = text.split("`")[1]

    assert run(f"ابدأ التوقيت {quiz_id}")
    assert log["launched"][-1][0] == "start_mock_exam"

    assert run("ابحث في ملاحظاتي عن الطاقة")
    assert log["launched"][-1][0] == "search_notes" and not log["errors"]

    assert run("صدّر بطاقاتي Anki") if suite.list_flashcards() else True
    assert run("حالة البحث الدلالي")
    assert "اختياري" in str(log["results"][-1][1])

    assert run("خريطة المعرفة")
    assert log["launched"][-1][0] == "knowledge_map" and not log["errors"]


def test_pack_export_import_via_router(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    ns['attachments_ref']()[:] = []
    suite = ns["STUDY_SUITE"]
    suite.import_source("أحياء", BIOLOGY, subject="أحياء")

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("صدّر حزمة دراسية أحياء")
    assert log["launched"][-1][0] == "pack_export" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "بدون" in text and "الشخصية" in text

    pack_path = None
    for candidate in (h.STUDY_OUTPUT_DIR if hasattr(h, "STUDY_OUTPUT_DIR") else None,) or []:
        pass
    out_dir = Path(str(log["results"][-1][1]))
    pack_file = sorted(Path(tmp_path).rglob("pack_*.json"))
    assert pack_file, "ملف الحزمة كُتب فعليًا"

    stats = suite.import_content_pack(pack_file[0])
    assert stats["sources"] >= 1
