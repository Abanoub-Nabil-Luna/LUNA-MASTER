# -*- coding: utf-8 -*-
"""اختبارات LOKY-075 — إدارة فروع التجارب."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_experiment_branches as leb  # noqa: E402


def test_feature_identity():
    assert "LOKY-075" in (leb.__doc__ or "")


def test_create_root_and_child():
    m = leb.ExperimentBranchManager()
    m.create("r1", "الأساس")
    m.create("c1", "تجربة أ", parent="r1", hypothesis="لو غيّرنا X فسينتقل Y")
    assert m.get("c1").parent == "r1" and m.get("c1").hypothesis != ""


def test_duplicate_id_rejected():
    m = leb.ExperimentBranchManager()
    m.create("a", "x")
    try:
        m.create("a", "y")
        assert False
    except ValueError:
        pass


def test_branch_from_missing_or_abandoned_parent():
    m = leb.ExperimentBranchManager()
    try:
        m.create("x", "يتيم", parent="لا_أوجد")
        assert False
    except ValueError:
        pass
    m.create("r", "أب")
    m.create("b", "ابن", parent="r")
    m.abandon("b", "لم تنجح")
    try:
        m.create("g", "حفيد من مُهجور", parent="b")
        assert False
    except ValueError:
        pass


def test_promote_flow_and_auto_abandon_children():
    m = leb.ExperimentBranchManager()
    m.create("r", "أب")
    m.create("w", "الفائز", parent="r")
    m.create("l", "الخاسر", parent="r")
    m.promote("w", "نجحت")
    assert m.get("w").status == leb.PROMOTED
    assert m.get("l").status == leb.ABANDONED
    assert "ترويج الأب" in m.get("l").notes[0]


def test_double_promote_rejected():
    m = leb.ExperimentBranchManager()
    m.create("a", "x")
    m.promote("a")
    try:
        m.promote("a")
        assert False
    except ValueError:
        pass


def test_abandon_reason_required_in_notes():
    m = leb.ExperimentBranchManager()
    m.create("a", "x")
    m.abandon("a", "النتيجة أسوأ")
    assert m.get("a").status == leb.ABANDONED
    assert "أسوأ" in m.get("a").notes[0]


def test_lineage_and_path_status():
    m = leb.ExperimentBranchManager()
    m.create("r", "جذر")
    m.create("mid", "وسط", parent="r")
    m.create("leaf", "ورقة", parent="mid")
    assert m.lineage("leaf") == ["r", "mid", "leaf"]
    assert m.path_status_ok("leaf") is True
    m.abandon("mid", "انهار")
    assert m.path_status_ok("leaf") is False


def test_active_and_stats():
    m = leb.ExperimentBranchManager()
    m.create("a", "1")
    m.create("b", "2")
    m.create("c", "3")
    m.promote("a")
    m.abandon("b", "لا")
    assert [x.id for x in m.active()] == ["c"]
    assert m.stats() == {leb.ACTIVE: 1, leb.PROMOTED: 1, leb.ABANDONED: 1}
