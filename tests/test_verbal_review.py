# -*- coding: utf-8 -*-
"""اختبارات المراجعة الشفوية (المواصفة: Voice Study Mode — نطق البطاقات ومراجعة شفوية).

كل تقرير شفوي يتدرج عبر محرك FSRS الحقيقي (review_flashcard → FsrsAdapter) —
بلا Mock وبلا جدولة موازية. جولة موجّه الأوامر كاملة عبر handle_media_study_command.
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

BIOLOGY = ("الخلية هي الوحدة الأساسية لبناء الكائنات الحية. النواة تحفظ المادة الوراثية. "
           "الميتوكوندريا مسؤولة عن التنفس الخلوي وإنتاج الطاقة. " * 2)


def _suite_with_due_cards(tmp_path, count=3):
    suite = StudySuite(tmp_path, llm=None)
    src = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    suite.generate_flashcards(src["id"], count=count)
    # بطاقات جديدة: مستحقة فورًا (due_at = الآن)
    return suite, src


def test_start_refuses_without_due_cards(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    with pytest.raises(StudySuiteError) as exc:
        suite.start_verbal_review()
    assert "مفيش بطاقات مستحقة" in str(exc.value)


def test_start_builds_session_and_hides_answers(tmp_path):
    suite, src = _suite_with_due_cards(tmp_path)
    session = suite.start_verbal_review()
    assert len(session["cards"]) == 3 and session["position"] == 0
    view = suite.verbal_review_view(session)
    assert view["position"] == 1 and view["total"] == 3
    assert view["front"] and "أعرف" in view["script"]
    assert not view.get("back"), "الإجابة مخفية لحد التقرير الشفوي"


def test_only_one_active_session(tmp_path):
    suite, src = _suite_with_due_cards(tmp_path)
    suite.start_verbal_review()
    with pytest.raises(StudySuiteError):
        suite.start_verbal_review()


def test_known_answer_grades_through_real_fsrs(tmp_path):
    suite, src = _suite_with_due_cards(tmp_path)
    suite.start_verbal_review()
    out = suite.answer_verbal_review(True)
    assert out["known"] == 1 and out["unknown"] == 0 and not out["completed"]
    card = next(c for c in suite._rows("flashcards"))
    assert card["reviews"] == 1 and card.get("scheduler") == "fsrs", "التدرج عبر FSRS الحقيقي"
    assert card["interval_days"] > 0, "التقوية بلا تقرير تحرّك الجدولة"
    assert not card.get("lapses")


def test_unknown_answer_records_lapse_and_finishes(tmp_path):
    suite, src = _suite_with_due_cards(tmp_path)
    session = suite.start_verbal_review()
    out = None
    while True:
        active = suite.active_verbal_review()
        if active is None:
            break
        view = suite.verbal_review_view(active)
        if view["done"]:
            break
        out = suite.answer_verbal_review(False)
    assert out["completed"] and out["unknown"] == 3
    lapsed = [c for c in suite._rows("flashcards") if c.get("lapses")]
    assert len(lapsed) == 3, "الخطأ الشفوي مسجل كهفوة في كل بطاقة"
    reloaded = StudySuite(tmp_path, llm=None)
    assert all(s["completed"] for s in reloaded._rows("verbal_reviews"))
    assert reloaded.active_verbal_review() is None


def test_answer_without_session_refused(tmp_path):
    suite, src = _suite_with_due_cards(tmp_path)
    with pytest.raises(StudySuiteError):
        suite.answer_verbal_review(True)
    assert suite.verbal_review_overview().startswith("## المراجعة الشفوية\nمفيش مراجعة")


def test_router_round_trip(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    suite = ns["STUDY_SUITE"]
    src = suite.import_source("أحياء", BIOLOGY, subject="أحياء")
    suite.generate_flashcards(src["id"], count=3)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("حالة المراجعة الشفوية")
    assert log["launched"][-1][0] == "verbal_state" and not log["errors"]
    assert "مفيش مراجعة شفوية" in str(log["results"][-1][1])

    assert run("مراجعة شفوية")
    assert log["launched"][-1][0] == "verbal_start" and not log["errors"]
    assert "مراجعة شفوية" in str(log["results"][-1][1]) and "أعرف" in str(log["results"][-1][1])

    assert run("أعرف")
    assert log["launched"][-1][0] == "verbal_known" and not log["errors"]
    assert "اتسجلت" in str(log["results"][-1][1])

    assert run("مش أعرف")
    assert log["launched"][-1][0] == "verbal_unknown" and not log["errors"]

    assert run("حالة المراجعة الشفوية")
    assert "من 3" in str(log["results"][-1][1]) or "المراجعة القادمة" in str(log["results"][-1][1])

    active = suite.active_verbal_review()
    while active is not None:
        run("مش أعرف")
        active = suite.active_verbal_review()
    assert run("مراجعة شفوية")
    assert log["errors"] and "مفيش بطاقات مستحقة" in str(log["errors"][-1][1]), \
        "المراجعة عبر FSRS أجّلت كل البطاقات — رفض صادق بدل جولة فارغة"
