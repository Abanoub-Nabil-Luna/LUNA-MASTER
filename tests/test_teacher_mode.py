# -*- coding: utf-8 -*-
"""اختبارات وضع المعلم الكامل (المواصفة: وضع معلم ينشئ الدروس والاختبارات والتدريبات).

لوحة المعلّم أعدادها حقيقية من التخزين فقط، وحزمة الدرس تجميع للمحركات
الحقيقية الموجودة (summarize / generate_quiz / generate_flashcards /
export_exam_sheet) — بلا محرك درس ثانٍ وبلا Mock.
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

PHYSICS = ("قانون نيوتن الأول ينص على أن الجسم يبقى في حالة سكون أو حركة منتظمة "
           "إلا إذا أثرت عليه قوة محصلة. قانون نيوتن الثاني يربط القوة بالكتلة "
           "والتسارع: F = m × a. القوة وحدتها النيوتن. قانون نيوتن الثالث: لكل "
           "فعل رد فعل مساوٍ له في المقدار ومعاكس في الاتجاه. " * 2)


def _suite(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")
    return suite, src


def test_overview_shows_real_counts_and_honest_empty_state(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    empty = suite.teacher_mode_overview()
    assert "المواد المتاحة: 0" in empty and "أرفق ملفًا" in empty
    suite, src = _suite(tmp_path)
    overview = suite.teacher_mode_overview()
    assert "المواد المتاحة: 1" in overview
    for command in ("حزمة درس", "ورقة امتحان آخر اختبار", "ابدأ عرض تفاعلي", "مختبر البرمجة"):
        assert command in overview, "اللوحة توجه المعلم للأوامر الحقيقية"


def test_lesson_pack_composes_real_engines(tmp_path):
    suite, src = _suite(tmp_path)
    pack = suite.create_teacher_lesson_pack(src["id"])
    assert pack["source_id"] == src["id"]
    assert pack["summary"], "ملخص الدرس من محرك التلخيص الحقيقي"
    assert pack["quiz_questions"] >= 3, "اختبار من مولّد الاختبارات الحقيقي"
    assert pack["card_count"] >= 3, "بطاقات من مولّد البطاقات الحقيقي"
    sheet = Path(pack["exam_sheet"])
    assert sheet.is_file(), "ورقة الامتحان ملف حقيقي على القرص"
    content = sheet.read_text(encoding="utf-8")
    assert "ورقة امتحان" in content and "نموذج الإجابة" in content
    quiz_ids = {q["id"] for q in suite._rows("quizzes")}
    assert pack["quiz_id"] in quiz_ids, "الاختبار محفوظ في مكانه الأصلي"
    reloaded = StudySuite(tmp_path, llm=None)
    assert reloaded.list_teacher_packs()[0]["id"] == pack["id"]


def test_lesson_pack_uses_latest_source_and_refuses_without_any(tmp_path):
    suite, src = _suite(tmp_path)
    pack = suite.create_teacher_lesson_pack("")
    assert pack["source_id"] == src["id"]
    empty = StudySuite(tmp_path / "empty", llm=None)
    with pytest.raises(StudySuiteError) as exc:
        empty.create_teacher_lesson_pack("")
    assert "مفيش مصدر" in str(exc.value)


def test_packs_overview_refuses_honestly_when_empty(tmp_path):
    suite, src = _suite(tmp_path)
    assert "مفيش حزم" in suite.teacher_packs_overview()
    pack = suite.create_teacher_lesson_pack(src["id"])
    overview = suite.teacher_packs_overview()
    assert "فيزياء" in overview and str(pack["card_count"]) in overview


def test_router_round_trip(tmp_path):
    ns, log = h.load(tmp_path, llm=None)
    suite = ns["STUDY_SUITE"]
    src = suite.import_source("فيزياء", PHYSICS, subject="فيزياء")

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("وضع المعلم")
    assert log["launched"][-1][0] == "teacher_overview" and not log["errors"]
    assert "وضع المعلم" in str(log["results"][-1][1]) and "حزمة درس" in str(log["results"][-1][1])

    assert run("حزم الدروس")
    assert log["launched"][-1][0] == "teacher_packs_list" and not log["errors"]
    assert "مفيش حزم" in str(log["results"][-1][1])

    assert run("حزمة درس")
    assert log["launched"][-1][0] == "teacher_pack" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "حزمة درس" in text and "ورقة امتحان" in text and "بطاقات" in text

    assert run("حزم الدروس")
    assert "فيزياء" in str(log["results"][-1][1])
