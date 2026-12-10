# -*- coding: utf-8 -*-
"""اختبارات LOKY-136 — مدير محفظة المشاريع."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_project_portfolio as lpp  # noqa: E402

DAY = 86400.0


def make_portfolio(now=100 * DAY, capacity=10.0):
    pf = lpp.ProjectPortfolio(weekly_capacity=capacity, now_fn=lambda: now)
    pf.add(lpp.Project("p1", "المساعد الصوتي", "رد صوتي كامل", 4.0, priority=1))
    pf.add(lpp.Project("p2", "ذاكرة طويلة", "استرجاع دقيق", 3.0, priority=2))
    pf.add(lpp.Project("p3", "واجهة جديدة", "تصميم نظيف", 5.0, priority=2))
    return pf


def test_feature_identity():
    assert "LOKY-136" in (lpp.__doc__ or "")


def test_capacity_overload_detected():
    pf = make_portfolio()
    pf.set_status("p1", lpp.ACTIVE)
    pf.set_status("p2", lpp.ACTIVE)
    rep = pf.capacity_report()
    assert rep["allocated"] == 7.0 and rep["overloaded"] is False
    pf.set_status("p3", lpp.ACTIVE)   # 12 ساعة > 10
    rep2 = pf.capacity_report()
    assert rep2["overloaded"] is True and rep2["warning"] is not None


def test_only_active_counted():
    pf = make_portfolio()
    pf.set_status("p1", lpp.ACTIVE)
    pf.set_status("p2", lpp.PAUSED)
    assert pf.allocated_hours() == 4.0


def test_stalled_detection():
    pf = lpp.ProjectPortfolio(10.0, now_fn=lambda: 100 * DAY)
    pf.add(lpp.Project("s1", "متوقف", "هدف", 2.0))
    pf.set_status("s1", lpp.ACTIVE)
    pf.update_progress("s1", 10.0)  # عند يوم 100
    pf2_now = 130 * DAY
    pf_stalled = lpp.ProjectPortfolio(10.0, now_fn=lambda: pf2_now)
    pf_stalled.add(lpp.Project("s1", "متوقف", "هدف", 2.0))
    pf_stalled.set_status("s1", lpp.ACTIVE)
    pf_stalled._projects["s1"].last_progress_ts = 100 * DAY
    out = pf_stalled.stalled_projects()
    assert len(out) == 1 and "30" in out[0]["reason"] or "تعثر" in out[0]["reason"]


def test_stalled_never_updated():
    pf = lpp.ProjectPortfolio(10.0, now_fn=lambda: 100 * DAY)
    pf.add(lpp.Project("s1", "بلا تقدم", "هدف", 2.0))
    pf.set_status("s1", lpp.ACTIVE)
    out = pf.stalled_projects()
    assert out == [{"project_id": "s1", "reason": "لا تقدم موثق إطلاقًا"}]


def test_priority_order():
    pf = make_portfolio()
    for pid in ("p1", "p2", "p3"):
        pf.set_status(pid, lpp.ACTIVE)
    assert pf.priority_order() == ["p1", "p2", "p3"]


def test_invalid_values_rejected():
    try:
        lpp.ProjectPortfolio(0, now_fn=lambda: 0)
        assert False
    except ValueError:
        pass
    pf = make_portfolio()
    try:
        pf.update_progress("p1", 150)
        assert False
    except ValueError:
        pass
    try:
        pf.set_status("p1", "حالة_شبح")
        assert False
    except ValueError:
        pass


def test_portfolio_report_shape():
    rep = make_portfolio().portfolio_report()
    assert rep["total"] == 3
    assert rep["by_status"][lpp.PLANNING] == 3
