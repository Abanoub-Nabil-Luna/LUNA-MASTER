# -*- coding: utf-8 -*-
"""اختبارات LOKY-058 — خريطة تطور LOKY."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_evolution_map as lem  # noqa: E402

DAY = 86400.0


def make_tracker():
    tr = lem.EvolutionTracker()
    tr.record(0 * DAY, lem.EV_RELEASE, "الإصدار 0.1")
    tr.record(1 * DAY, lem.EV_FEATURE, "سجل القرارات")
    tr.record(2 * DAY, lem.EV_FEATURE, "مقياس الثقة")
    tr.record(5 * DAY, lem.EV_DECISION, "إلغاء بديل OPA")
    tr.record(6 * DAY, lem.EV_RELEASE, "الإصدار 0.2")
    return tr


def test_feature_identity():
    assert "LOKY-058" in (lem.__doc__ or "")


def test_build_map_counts():
    m = make_tracker().build_map()
    assert m.total == 5
    assert m.by_type[lem.EV_FEATURE] == 2 and m.by_type[lem.EV_RELEASE] == 2
    assert m.first_event == "الإصدار 0.1" and m.last_event == "الإصدار 0.2"


def test_growth_streak():
    m = make_tracker().build_map()
    # أيام 0,1,2 متتالية ثم 5,6: أطول سلسلة = 3 أيام
    assert m.longest_growth_streak == 3
    assert m.growth_streak_days == 3 * DAY


def test_unsorted_timestamps_rejected():
    tr = lem.EvolutionTracker()
    tr.record(10 * DAY, lem.EV_FEATURE, "أ")
    try:
        tr.record(5 * DAY, lem.EV_FEATURE, "ب")
        assert False
    except ValueError:
        pass


def test_unknown_kind_rejected():
    tr = lem.EvolutionTracker()
    try:
        tr.record(0, "نوع_شبح", "س")
        assert False
    except ValueError:
        pass


def test_empty_map_is_honest():
    m = lem.EvolutionTracker().build_map()
    assert m.total == 0 and m.first_event is None and m.longest_growth_streak == 0


def test_injected_clock():
    calls = {"n": 0}
    def clock():
        calls["n"] += 1
        return 100.0
    tr = lem.EvolutionTracker(now_fn=clock)
    tr.record(None, lem.EV_FEATURE, "تلقائي")
    assert calls["n"] == 1 and tr.events()[0].ts == 100.0
