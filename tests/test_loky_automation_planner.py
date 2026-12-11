# -*- coding: utf-8 -*-
"""اختبارات LOKY-067 — منشئ الأتمتة (القلب المنطقي)."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_automation_planner as lap  # noqa: E402


def make_planner():
    return lap.AutomationPlanner(allowed_actions={
        "تسجيل_ملاحظة": lambda p: f"سُجلت: {p.get('نص', '')}",
        "تجميع_بيانات": lambda p: f"جُمعت من {p.get('مصدر', '')}",
    })


def make_plan(**overrides):
    d = dict(
        plan_id="p1", name="أرشفة يومية",
        steps=[
            lap.AutomationStep("s1", "تسجيل_ملاحظة", {"نص": "بدء الأرشفة"}, next_step="s2"),
            lap.AutomationStep("s2", "تجميع_بيانات", {"مصدر": "مجلد الأعمال"}, next_step=None),
        ],
    )
    d.update(overrides)
    return lap.AutomationPlan(**d)


def test_feature_identity():
    assert "LOKY-067" in (lap.__doc__ or "")


def test_valid_plan_saves():
    pl = make_planner()
    saved = pl.create_plan(make_plan())
    assert pl.list_plans() == ["p1"] and saved.name == "أرشفة يومية"


def test_unknown_action_rejected():
    pl = make_planner()
    bad = make_plan(steps=[lap.AutomationStep("s1", "حذف_القرص_C", {})])
    try:
        pl.create_plan(bad)
        assert False
    except ValueError as e:
        assert "غير مسموح" in str(e)


def test_dangling_reference_detected():
    pl = make_planner()
    bad = make_plan(steps=[
        lap.AutomationStep("s1", "تسجيل_ملاحظة", {}, next_step="شبح"),
    ])
    try:
        pl.create_plan(bad)
        assert False
    except ValueError as e:
        assert "غير موجود" in str(e)


def test_cycle_detected():
    pl = make_planner()
    bad = make_plan(steps=[
        lap.AutomationStep("s1", "تسجيل_ملاحظة", {}, next_step="s2"),
        lap.AutomationStep("s2", "تجميع_بيانات", {}, next_step="s1"),
    ])
    try:
        pl.create_plan(bad)
        assert False
    except ValueError as e:
        assert "حلقة" in str(e)


def test_event_trigger_requires_event_name():
    pl = make_planner()
    bad = make_plan(trigger=lap.TRIGGER_EVENT)
    try:
        pl.create_plan(bad)
        assert False
    except ValueError:
        pass
    ok = make_plan(trigger=lap.TRIGGER_EVENT, event_name="انتهاء_يوم")
    pl.create_plan(ok)


def test_dry_run_has_no_side_effects():
    pl = make_planner()
    pl.create_plan(make_plan())
    seq = pl.dry_run("p1")
    assert [s["step"] for s in seq] == ["s1", "s2"]
    assert seq[1]["params"]["مصدر"] == "مجلد الأعمال"


def test_execute_runs_and_stops_on_failure():
    pl = lap.AutomationPlanner(allowed_actions={
        "تسجيل_ملاحظة": lambda p: "تم",
        "ينفجر": lambda p: (_ for _ in ()).throw(RuntimeError("خطأ مقصود")),
    })
    pl.create_plan(make_plan(steps=[
        lap.AutomationStep("s1", "تسجيل_ملاحظة", {}, next_step="s2"),
        lap.AutomationStep("s2", "ينفجر", {}, next_step="s3"),
        lap.AutomationStep("s3", "تسجيل_ملاحظة", {}),
    ]))
    res = pl.execute("p1")
    assert res[0]["ok"] is True
    assert res[1]["ok"] is False and "مقصود" in res[1]["error"]
    assert len(res) == 2  # توقف عند الفشل


def test_empty_actions_rejected():
    try:
        lap.AutomationPlanner(allowed_actions={})
        assert False
    except ValueError:
        pass


def test_duplicate_plan_rejected():
    pl = make_planner()
    pl.create_plan(make_plan())
    try:
        pl.create_plan(make_plan())
        assert False
    except ValueError:
        pass
