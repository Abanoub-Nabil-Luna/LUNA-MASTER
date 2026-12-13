# -*- coding: utf-8 -*-
"""اختبارات روتين الدراسة (قسم 9: روتين أسبوعي متكرر يظهر تلقائيًا في حصاد اليوم).

كل شيء على كود التطبيق الحقيقي عبر StudySuite وموجّه الأوامر (study_harness)
— نموذج للاختبارات فقط، والمخزن حقيقي (JSON ذري) بلا Mock.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite, StudySuiteError  # noqa: E402

MONDAY = date(2026, 1, 5)        # اثنين
SATURDAY = date(2026, 1, 10)     # سبت


def test_add_routine_persists_with_normalized_days_and_minutes(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    item = suite.add_routine("مراجعة رياضيات", [5, 6, 5], minutes=999, subject="رياضيات",
                             time_hint="18:30")
    assert item["days"] == [5, 6] and item["minutes"] == 240 and item["active"] is True
    assert item["id"] and item["created_at"]
    assert [r["title"] for r in suite.list_routines()] == ["مراجعة رياضيات"]
    reloaded = StudySuite(tmp_path, llm=None)
    assert [r["id"] for r in reloaded.list_routines()] == [item["id"]]


def test_add_routine_rejects_empty_title_and_empty_days(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    with pytest.raises(StudySuiteError):
        suite.add_routine("   ", [5])
    with pytest.raises(StudySuiteError):
        suite.add_routine("مراجعة", [])
    assert suite.list_routines() == []


def test_today_routines_filters_by_weekday_and_sorts_by_time_hint(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    late = suite.add_routine("مراجعة عامة", [0, 5], minutes=20, time_hint="20:00")
    early = suite.add_routine("بطاقات الصباح", [0], minutes=15, time_hint="07:00")
    saturday_only = suite.add_routine("امتحان قصير", [5], minutes=30)
    monday = [r["title"] for r in suite.today_routines(MONDAY)]
    assert monday == ["بطاقات الصباح", "مراجعة عامة"]
    saturday = [r["title"] for r in suite.today_routines(SATURDAY)]
    assert saturday == ["امتحان قصير", "مراجعة عامة"]  # الروتين بلا وقت يترتب أولًا
    assert early["id"] in {r["id"] for r in suite.today_routines(MONDAY)}
    assert saturday_only["id"] not in {r["id"] for r in suite.today_routines(MONDAY)}


def test_remove_routine_by_id_or_title_keeps_file_record(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    item = suite.add_routine("مراجعة فيزياء", [5])
    assert suite.remove_routine("مراجعة فيزياء") is True
    assert suite.list_routines() == []
    assert suite.remove_routine(item["id"]) is False, "محذوف لا يُحذف مرتين"
    assert suite._rows("routines"), "سجل الروتين المحذوف يبقى في الملف"
    assert suite.remove_routine("غير موجود") is False


def test_daily_digest_and_text_include_routine_lines_on_the_right_day(tmp_path):
    suite = StudySuite(tmp_path, llm=None)
    suite.add_routine("مراجعة رياضيات", [0], minutes=45, time_hint="18:30")
    digest = suite.daily_digest(MONDAY)
    assert [r["title"] for r in digest["routines"]] == ["مراجعة رياضيات"]
    text = suite.daily_digest_text(MONDAY)
    assert "روتينك النهاردة" in text and "مراجعة رياضيات" in text and "18:30" in text
    empty = suite.daily_digest_text(SATURDAY)
    assert "روتينك النهاردة" not in empty


def test_routine_commands_route_to_real_modes(tmp_path):
    ns, log = h.load(tmp_path, llm=None)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("أضف روتين مراجعة رياضيات كل سبت وأحد 45 دقيقة")
    assert log["launched"][-1][0] == "routine_add" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "مراجعة رياضيات" in text and "السبت" in text and "الأحد" in text
    assert "45 دقيقة" in text

    assert run("روتين دراستي")
    assert log["launched"][-1][0] == "routine_list" and not log["errors"]
    listing = str(log["results"][-1][1])
    assert "مراجعة رياضيات" in listing and "السبت" in listing

    assert run("احذف روتين مراجعة رياضيات")
    assert log["launched"][-1][0] == "routine_remove" and not log["errors"]
    assert ns["STUDY_SUITE"].list_routines() == []
    assert run("احذف روتين مراجعة رياضيات")
    assert "مفيش روتين نشط" in str(log["results"][-1][1])


def test_routine_add_without_days_fails_honestly_with_guidance(tmp_path):
    ns, log = h.load(tmp_path, llm=None)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("أضف روتين مذاكرة عشوائية")
    assert log["errors"], "روتين بلا أيام يُرفض بصدق ويصل للمستخدم"
    assert "حدد أيام الروتين" in str(log["errors"][-1][1])
    assert ns["STUDY_SUITE"].list_routines() == []


def test_routine_add_every_day_and_time_hint_parsing(tmp_path):
    ns, log = h.load(tmp_path, llm=None)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("أضف روتين قراءة قبل النوم كل يوم 20 دقيقة الساعة 21:30")
    assert log["launched"][-1][0] == "routine_add" and not log["errors"]
    text = str(log["results"][-1][1])
    assert "قراءة قبل النوم" in text and "الساعة 21:30" in text
    assert [r["days"] for r in ns["STUDY_SUITE"].list_routines()] == [[0, 1, 2, 3, 4, 5, 6]]
