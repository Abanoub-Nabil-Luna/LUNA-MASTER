# -*- coding: utf-8 -*-
"""ذكاء الوقت (النظام 38): خطة اليوم وسجل الجلسات فوق مكوّنات موجودة.

يثبت ترتيب الأولويات (متأخر → اليوم → بلا موعد → قادم)، والحدود المعلنة
لكتل التركيز، وصدق التقرير الأسبوعي (الغائب «مفيش جلسات»)، وأن الاقتراح
قواعده صريحة على بيانات محقونة — بلا شبكة وبلا موديل.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
for candidate in (str(BASE), str(BASE / "modules")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

from features.loky_time_intelligence import (  # noqa: E402
    FEATURE_ID,
    TimeLedger,
    day_plan,
    parse_due,
    streak_lines,
    suggest,
)

# مرجع زمني حي (مقصوص للساعة): مدقق «المستقبل» في add_session يقارن بالساعة
# الحقيقية، فثبت تاريخ معين يتحول إلى ماضٍ مع مرور الأيام ويفشل الاختبار زمنيًا.
NOW = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)


def test_feature_identity():
    assert FEATURE_ID == "LOKY-038"


def test_parse_due_tolerates_iso_and_refuses_garbage_without_guessing():
    assert parse_due("2026-12-15T10:00:00+02:00").hour == 10
    assert parse_due("2026-12-15T10:00:00Z").tzinfo is not None
    naive = parse_due("2026-12-15T10:00:00")
    assert naive.tzinfo is not None  # ناقص التوقيت يُفترض UTC صراحة لا صمتًا
    assert parse_due("كلام مش موعد") is None
    assert parse_due(None) is None
    assert parse_due("") is None


def test_day_plan_orders_overdue_today_unscheduled_upcoming():
    tasks = [
        {"content": "الأسبوع القادم", "due": "2026-12-20T10:00:00+00:00"},
        {"content": "بلا موعد"},
        {"content": "مهمة النهاردة", "due": "2026-12-15T18:00:00+00:00"},
        {"content": "مهمة متأخرة", "due": "2026-12-14T10:00:00+00:00"},
        {"content": "منجزة", "done": True, "due": "2026-12-14T10:00:00+00:00"},
        {"content": "   "},
    ]
    plan = day_plan(NOW, tasks)
    assert [block["content"] for block in plan["focus_blocks"]] == [
        "مهمة متأخرة", "مهمة النهاردة", "بلا موعد",
    ]
    assert [item["content"] for item in plan["unplanned"]] == ["الأسبوع القادم"]
    assert plan["unplanned"][0]["reason"] == "future_due_date"
    assert plan["focus_blocks"][0]["bucket"] == "overdue"
    assert "(متأخر عن موعده)" in plan["text"]


def test_day_plan_limits_blocks_and_reports_the_rest_honestly():
    tasks = [{"content": f"مهمة {index}"} for index in range(1, 7)]
    plan = day_plan(NOW, tasks, max_blocks=2)
    assert len(plan["focus_blocks"]) == 2
    assert [item["content"] for item in plan["unplanned"]] == [f"مهمة {index}" for index in range(3, 7)]
    assert "بلا كتلة اليوم" in plan["text"]


def test_day_plan_validates_inputs():
    with pytest.raises(ValueError):
        day_plan(NOW, [{"content": "س"}], focus_minutes=10)
    with pytest.raises(ValueError):
        day_plan(NOW, [{"content": "س"}], focus_minutes=200)
    with pytest.raises(ValueError):
        day_plan(NOW, [{"content": "س"}], max_blocks=9)
    with pytest.raises(ValueError):
        day_plan(NOW, "ليست قائمة")


def test_ledger_add_session_validates_and_persists(tmp_path):
    path = tmp_path / "time.json"
    ledger = TimeLedger(path)
    ledger.add_session(25, "مراجعة رياضيات", when=NOW)
    ledger.add_session(50, "قراءة", when=NOW - timedelta(days=1))

    reloaded = TimeLedger(path)
    assert reloaded.weekly_report(now=NOW)["sessions"] == 2

    for bad in (0, -5, 2000, "نص", True, 25.5):
        with pytest.raises(ValueError):
            ledger.add_session(bad, "جلسة", when=NOW)
    with pytest.raises(ValueError, match="المستقبل"):
        ledger.add_session(25, "جلسة مستقبلية", when=NOW + timedelta(days=1))


def test_ledger_weekly_report_is_windowed_and_honest(tmp_path):
    path = tmp_path / "time.json"
    ledger = TimeLedger(path)
    assert ledger.weekly_report(now=NOW)["sessions"] == 0
    assert "مفيش جلسات" in ledger.report_text(now=NOW)

    ledger.add_session(60, "ب", when=NOW - timedelta(days=2))
    ledger.add_session(30, "أ", when=NOW)
    ledger.add_session(90, "قديم", when=NOW - timedelta(days=10))

    report = ledger.weekly_report(now=NOW)
    assert report["sessions"] == 2
    assert report["total_minutes"] == 90
    assert report["best_day"] == (NOW - timedelta(days=2)).date().isoformat()  # أكبر دقائق لا أحدث يوم
    assert report["average_minutes"] == 45
    assert "90 دقيقة" in ledger.report_text(now=NOW)


def test_ledger_corrupt_file_fails_closed_without_overwriting(tmp_path):
    path = tmp_path / "time.json"
    original = "بيانات تالفة"
    path.write_text(original, encoding="utf-8")
    ledger = TimeLedger(path)
    with pytest.raises(ValueError, match="تالف"):
        ledger.weekly_report(now=NOW)
    assert path.read_text(encoding="utf-8") == original


def test_streak_lines_come_only_from_injected_summary():
    lines = streak_lines({"current": 5, "studied_today": False})
    assert len(lines) == 2 and "5 يوم" in lines[0] and "لتحمي" in lines[1]
    assert streak_lines({"current": 5, "studied_today": True}) == ["• السلسلة الدراسية: 5 يوم متتالي."]
    assert streak_lines(None) == ["• السلسلة الدراسية: غير متاح الآن."]
    assert streak_lines({"current": "ثلاثة"}) == ["• السلسلة الدراسية: غير متاح الآن."]


def test_suggest_rules_are_explicit():
    assert suggest(weekly_minutes=None)["minutes"] == 25
    assert suggest(weekly_minutes=50)["minutes"] == 25
    assert suggest(weekly_minutes=200)["minutes"] == 50
    assert suggest(weekly_minutes=900)["minutes"] == 50
    reasons = {
        suggest(weekly_minutes=None)["reason"],
        suggest(weekly_minutes=50)["reason"],
        suggest(weekly_minutes=200)["reason"],
        suggest(weekly_minutes=900)["reason"],
    }
    assert len(reasons) == 4  # كل حالة سبب صريح مختلف


def test_suggest_combines_ledger_report_and_streak(tmp_path):
    ledger = TimeLedger(tmp_path / "time.json")
    ledger.add_session(75, "جلسة", when=NOW)
    report = ledger.weekly_report(now=NOW)
    suggestion = suggest(now=NOW, weekly_minutes=report["total_minutes"], streak_summary={"current": 3, "studied_today": False})
    assert suggestion["minutes"] == 25  # 75 دقيقة < 100
    assert "3 يوم" in suggestion["text"] and "لتحمي" in suggestion["text"]


def test_ledger_rejects_fractional_boolean_and_future_session_values(tmp_path):
    ledger = TimeLedger(tmp_path / "time.json")
    for bad in (1.5, True, "25"):
        with pytest.raises(ValueError):
            ledger.add_session(bad, "جلسة", when=NOW)
    with pytest.raises(ValueError):
        ledger.add_session(25, "جلسة", when=NOW + timedelta(days=1))


def test_weekly_report_excludes_future_sessions_from_persisted_store(tmp_path):
    import json
    path = tmp_path / "time.json"
    path.write_text(json.dumps({
        "sessions": [
            {"when": NOW.isoformat(), "minutes": 25, "label": "حالي"},
            {"when": (NOW + timedelta(days=1)).isoformat(), "minutes": 90, "label": "مستقبل"},
        ]
    }), encoding="utf-8")
    report = TimeLedger(path).weekly_report(now=NOW)
    assert report["sessions"] == 1
    assert report["total_minutes"] == 25


def test_ledger_corrupt_store_is_not_silently_overwritten(tmp_path):
    path = tmp_path / "time.json"
    path.write_text("broken JSON", encoding="utf-8")
    ledger = TimeLedger(path)
    with pytest.raises(ValueError):
        ledger.add_session(25, "جلسة", when=NOW)
    assert path.read_text(encoding="utf-8") == "broken JSON"


def test_day_plan_rejects_bool_and_fractional_configuration():
    with pytest.raises(ValueError):
        day_plan(NOW, [], focus_minutes=True)
    with pytest.raises(ValueError):
        day_plan(NOW, [], max_blocks=2.5)


def test_suggest_rejects_non_finite_or_negative_minutes():
    for bad in (-1, float("nan"), float("inf"), True, "60"):
        with pytest.raises(ValueError):
            suggest(weekly_minutes=bad)


def test_ledger_limit_refuses_new_record_without_dropping_old_sessions(tmp_path, monkeypatch):
    import features.loky_time_intelligence as time_module
    path = tmp_path / "time.json"
    ledger = TimeLedger(path)
    ledger.add_session(25, "جلسة قديمة", when=NOW - timedelta(days=1))
    monkeypatch.setattr(time_module, "_MAX_SESSIONS", 1)
    before = path.read_bytes()
    with pytest.raises(ValueError, match="لا تُحذف"):
        ledger.add_session(30, "جلسة جديدة", when=NOW)
    assert path.read_bytes() == before
    assert TimeLedger(path).weekly_report(now=NOW)["sessions"] == 1


def test_rejects_symlinked_storage_parent(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    link = tmp_path / "time-link"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are unavailable on this platform")
    with pytest.raises(ValueError, match="رابطًا رمزيًا"):
        TimeLedger(link / "time.json").weekly_report()



def test_two_time_ledger_instances_preserve_each_others_sessions(tmp_path):
    path = tmp_path / "shared-time-ledger.json"
    first = TimeLedger(path)
    second = TimeLedger(path)

    first.add_session(20, "جلسة النسخة الأولى")
    second.add_session(35, "جلسة النسخة الثانية")

    report = first.weekly_report()
    assert report["sessions"] == 2
    assert report["total_minutes"] == 55
