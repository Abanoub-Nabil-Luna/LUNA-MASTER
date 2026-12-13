# -*- coding: utf-8 -*-
"""اختبارات خطة الأسبوع (قسم 9 من المواصفة — التخطيط الأسبوعي وإعادة توزيع المتأخر).

كل شيء على كود التطبيق الحقيقي عبر StudySuite وموجّه الأوامر (study_harness)
— نموذج للاختبارات فقط، والمحرك والمخزن حقيقيان.
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

import study_harness as h  # noqa: E402
from loky_study_suite import StudySuite  # noqa: E402


def _suite_with_plan(tmp_path, *, overdue_items=2, done_first=False):
    suite = StudySuite(tmp_path, llm=None)
    suite.import_source("أحياء", "البناء الضوئي في الخلية النباتية يحول ضوء الشمس إلى طاقة كيميائية. " * 3,
                        subject="أحياء")
    exam = (date.today() + timedelta(days=10)).isoformat()
    suite.create_study_plan("أحياء", ["البناء الضوئي", "التنفس الخلوي", "الانقسام"], exam, minutes_per_day=45)
    plans = suite._rows("plans")
    today = date.today()
    for index in range(min(overdue_items, len(plans[0]["schedule"]))):
        plans[0]["schedule"][index]["date"] = (today - timedelta(days=index + 2)).isoformat()
        if done_first and index == 0:
            plans[0]["schedule"][index]["done"] = True
    suite._save_rows("plans", plans)
    return suite, plans[0]["id"]


def test_weekly_plan_covers_seven_days_with_arabic_weekdays(tmp_path):
    suite, _ = _suite_with_plan(tmp_path)
    week = suite.weekly_plan()
    assert len(week["days"]) == 7
    assert week["days"][0]["today"] is True and week["days"][1]["today"] is False
    assert week["days"][0]["weekday"] in StudySuite.WEEKDAY_NAMES_AR
    assert week["days"][1]["date"] == (date.today() + timedelta(days=1)).isoformat()


def test_weekly_plan_redistributes_overdue_without_piling_one_day(tmp_path):
    suite, _ = _suite_with_plan(tmp_path, overdue_items=3)
    week = suite.weekly_plan()
    assert week["overdue_redistributed"] == 3
    counts = [len(d["items"]) for d in week["days"]]
    assert counts[0] >= 1, "المتأخر يبدأ من اليوم"
    assert max(counts) - min(counts) <= 1, "التوزيع بالتناوب فلا يتراكم يوم واحد"
    redistributed = [x for d in week["days"] for x in d["items"] if x.get("redistributed")]
    assert len(redistributed) == 3
    assert all(x["minutes"] for x in redistributed)


def test_weekly_plan_keeps_done_items_out_and_future_in_place(tmp_path):
    suite, plan_id = _suite_with_plan(tmp_path, overdue_items=2, done_first=True)
    week = suite.weekly_plan()
    all_items = [x for d in week["days"] for x in d["items"]]
    assert not any(x["number"] == 1 and not x.get("redistributed")
                   for x in all_items), "المنجز لا يعود مهمة"
    # بند مستقبلي داخل الأسبوع يبقى في يومه المجدول
    future = [x for x in all_items if not x.get("redistributed")]
    assert future, "بنود الأيام القادمة تظهر في أيامها"
    for x in future:
        assert x["date"] >= date.today().isoformat()


def test_weekly_plan_exam_countdown_and_due_cards_from_real_data(tmp_path):
    suite, _ = _suite_with_plan(tmp_path)
    suite.generate_flashcards(suite.list_sources()[0]["id"], count=3)
    week = suite.weekly_plan()
    assert week["exams"], "الامتحان القادم يظهر بعدّاد من تاريخه الفعلي"
    assert week["exams"][0]["subject"] == "أحياء" and 0 <= week["exams"][0]["days_left"] <= 10
    assert week["due_cards"] >= 1, "بطاقات FSRS المستحقة من الحالة الفعلية"
    assert week["total_minutes"] > 0


def test_weekly_plan_days_param_clamped(tmp_path):
    suite, _ = _suite_with_plan(tmp_path)
    assert len(suite.weekly_plan(days=100)["days"]) == 14
    assert len(suite.weekly_plan(days=0)["days"]) == 1


# ---------------------------------------------------------------- المسار الحقيقي
def test_weekly_plan_via_router_with_plan_and_honest_refusal_without(tmp_path):
    ns, log = h.load(tmp_path, llm=None)

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command)

    assert run("خطة الأسبوع")
    assert log["launched"][-1][0] == "plan_week" and not log["errors"]
    assert "ما عندكش خطط" in str(log["results"][-1][1]), "بلا خطط يرفض بصدق ويوجه لإنشاء خطة"

    suite = ns["STUDY_SUITE"]
    suite.import_source("أحياء", "البناء الضوئي في الخلية النباتية يحول ضوء الشمس إلى طاقة كيميائية. " * 3,
                        subject="أحياء")
    exam = (date.today() + timedelta(days=10)).isoformat()
    suite.create_study_plan("أحياء", ["البناء الضوئي", "التنفس الخلوي"], exam, minutes_per_day=45)
    plans = suite._rows("plans")
    plans[0]["schedule"][0]["date"] = (date.today() - timedelta(days=3)).isoformat()
    suite._save_rows("plans", plans)

    assert run("خطة الأسبوع")
    text = str(log["results"][-1][1])
    assert "خطة الأسبوع" in text and "معاد توزيعها" in text
    assert "بعد 10 يوم" in text or "امتحان أحياء" in text
    assert "إجمالي الأسبوع" in text
    assert not log["errors"]
