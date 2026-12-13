# -*- coding: utf-8 -*-
"""اختبار المسار الحقيقي للخطة التكيفية (المرحلة B).

يثبت عبر موجّه الأوامر والعامل الخلفي الحقيقيين (بدل استدعاء مباشر) أن أمر
المستخدم «خطة مذاكرة» يصل إلى create_adaptive_plan — لا create_study_plan —
وأن «حدّث خطتي» يعيد ترتيب الخطة بأمان مع الحفاظ على المنجز.
"""
from __future__ import annotations

import re
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import study_harness as h  # noqa: E402

AR = ("البناء الضوئي يحول الطاقة الضوئية إلى طاقة كيميائية داخل البلاستيدات الخضراء.\n\n"
      "الميتوكوندريا تطلق الطاقة من خلال التنفس الخلوي، والنواة تخزن المعلومات الوراثية.\n\n"
      "قانون نيوتن الثاني يربط القوة بالكتلة والتسارع: F = m × a.\n\n"
      "الدالة علاقة تربط كل عنصر في المجال بعنصر واحد في المدى.")
ID = r"[a-f0-9]{12}"
EXAM = (date.today() + timedelta(days=14)).isoformat()


@pytest.fixture
def app(tmp_path):
    ns, log = h.load(tmp_path)
    doc = tmp_path / "bio.txt"
    doc.write_text(AR, encoding="utf-8")
    ns["attachments_ref"]()[:] = [{"name": "bio.txt", "path": str(doc), "content": AR, "kind": "text"}]

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        consumed = ns["handle_media_study_command"](command)
        return consumed, log

    return ns, log, run


def _result_text(log):
    return "\n".join(str(x[1] if isinstance(x, tuple) else x) for x in log["results"])


def test_plan_command_saves_an_adaptive_plan_not_a_classic_one(app):
    ns, log, run = app
    consumed, _ = run(f"أنشئ خطة مذاكرة: أحياء | البلاستيدات، التنفس الخلوي | {EXAM} | 45")
    assert consumed
    plan_id = re.search(rf"معرّف الخطة: `({ID})`", _result_text(log)).group(1)
    plans = ns["STUDY_SUITE"].list_plans()
    saved = next(p for p in plans if p["id"] == plan_id)
    assert saved.get("kind") == "adaptive", "أمر الخطة وصل إلى create_adaptive_plan لا التقليدية"
    assert saved.get("weights") is not None and saved.get("dependencies") is not None
    assert any("السبب:" in line or "وزن" in line for line in _result_text(log).splitlines()), \
        "سبب أولوية الموضوع ظاهر للمستخدم في الرد"


def test_plan_refresh_reorders_remaining_and_keeps_done_items(app):
    ns, log, run = app
    run(f"أنشئ خطة مذاكرة: أحياء | البلاستيدات، التنفس الخلوي | {EXAM} | 45")
    plan_id = re.search(rf"معرّف الخطة: `({ID})`", _result_text(log)).group(1)
    suite = ns["STUDY_SUITE"]
    saved = next(p for p in suite.list_plans() if p["id"] == plan_id)
    teaching = next(i for i in saved["schedule"] if i["kind"] == "تعلم وفهم")
    index = saved["schedule"].index(teaching)
    assert suite.mark_plan_item(plan_id, index, True)
    # بيانات جديدة: خطأ متكرر في موضوع متبقٍ يرفع أولويته عند التحديث.
    suite.record_answer("التنفس الخلوي", "س", "independent", False, subject="أحياء")
    suite.record_answer("التنفس الخلوي", "س2", "independent", False, subject="أحياء")
    consumed, _ = run("حدّث خطتي")
    assert consumed
    refreshed = next(p for p in suite.list_plans() if p["id"] == plan_id)
    assert refreshed.get("refresh_count") == 1
    assert refreshed.get("refreshed_at")
    assert any(i.get("done") for i in refreshed["schedule"]), "البنود المنجزة بقيت محفوظة"
    saved_ids = {i["id"] for p in suite.list_plans() for i in []}  # لا صفوف خطة مكررة
    assert len([p for p in suite.list_plans() if p.get("kind") == "adaptive"]) == 1, \
        "التحديث أعاد استخدام نفس الخطة ولم ينشئ نسخة ثانية"
    remaining_text = _result_text(log)
    assert "البنود المنجزة بقيت محفوظة" in remaining_text
    # خطة اليوم تعرض البنود المستحقة من الخطة المحدثة نفسها.
    consumed, _ = run("خطة اليوم")
    assert plan_id in _result_text(log)
