# -*- coding: utf-8 -*-
"""اختبارات LOKY-070/135 — سجل القرارات."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_decision_journal as ldj  # noqa: E402


def test_feature_identity():
    assert "LOKY-070" in (ldj.__doc__ or "") and "LOKY-135" in (ldj.__doc__ or "")


def test_record_and_get():
    j = ldj.DecisionJournal()
    did = j.record("نقل ملفات للمجلد B", causes=["القرص C ممتلئ"], alternatives=["حذف"], expected="مساحة أسرع")
    d = j.get(did)
    assert d["title"] == "نقل ملفات للمجلد B" and d["causes"] == ["القرص C ممتلئ"]
    assert d["outcome"] is None and j.pending()[0]["id"] == did


def test_link_outcome_once_only():
    j = ldj.DecisionJournal()
    did = j.record("قرار")
    assert j.link_outcome(did, "نجح", True)["status"] == "ok"
    assert j.link_outcome(did, "مرة أخرى", True)["status"] == "error_already_resolved"


def test_link_unknown_is_honest():
    assert ldj.DecisionJournal().link_outcome("D999", "x", True)["status"] == "error_not_found"


def test_stats_success_rate():
    j = ldj.DecisionJournal()
    a = j.record("قرار 1")
    b = j.record("قرار 2")
    c = j.record("قرار 3")
    j.link_outcome(a, "x", True)
    j.link_outcome(b, "y", True)
    j.link_outcome(c, "z", False)
    s = j.stats()
    assert s == {"total": 3, "resolved": 2, "success_rate": 0.5}
