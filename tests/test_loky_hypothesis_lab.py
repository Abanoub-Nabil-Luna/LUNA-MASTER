# -*- coding: utf-8 -*-
"""اختبارات LOKY-111 — مولّد الفرضيات واختبارها."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_hypothesis_lab as lhl  # noqa: E402


def make_lab(min_tests=5):
    lab = lhl.HypothesisLab(min_tests=min_tests)
    obs = [
        ("الرد المختصر", "فهم أسرع", True),
        ("الرد المختصر", "فهم أسرع", True),
        ("الرد الطويل", "فهم أسرع", False),
        ("الصمت المطول", "إلغاء", False),
    ]
    lab.generate_from_observations(obs)
    return lab


def test_feature_identity():
    assert "LOKY-111" in (lhl.__doc__ or "")


def test_generate_only_constant_correlations():
    lab = make_lab()
    hyps = lab.list_by_status(lhl.CANDIDATE)
    stmts = {h.statement for h in hyps}
    assert any("الرد المختصر" in s for s in stmts)
    assert not any("الصمت المطول" in s for s in stmts)  # لم يتحقق دائمًا


def test_judge_before_min_tests_inconclusive():
    lab = make_lab(min_tests=5)
    h = lab.list_by_status(lhl.CANDIDATE)[0]
    lab.start_testing(h.hyp_id)
    for _ in range(3):
        lab.record_test(h.hyp_id, True)
    j = lab.judge(h.hyp_id)
    assert j["verdict"] == lhl.INCONCLUSIVE


def test_confirm_flow():
    lab = make_lab(min_tests=5)
    h = lab.list_by_status(lhl.CANDIDATE)[0]
    lab.start_testing(h.hyp_id)
    for _ in range(5):
        lab.record_test(h.hyp_id, True)
    j = lab.judge(h.hyp_id)
    assert j["verdict"] == lhl.CONFIRMED and j["rate"] == 1.0


def test_refute_flow():
    lab = make_lab(min_tests=5)
    h = lab.list_by_status(lhl.CANDIDATE)[0]
    lab.start_testing(h.hyp_id)
    for _ in range(5):
        lab.record_test(h.hyp_id, False)
    assert lab.judge(h.hyp_id)["verdict"] == lhl.REFUTED


def test_non_independent_tests_block_verdict():
    lab = make_lab(min_tests=2)
    h = lab.list_by_status(lhl.CANDIDATE)[0]
    lab.start_testing(h.hyp_id)
    lab.record_test(h.hyp_id, True, independent=True)
    lab.record_test(h.hyp_id, True, independent=False)
    j = lab.judge(h.hyp_id)
    assert j["verdict"] == lhl.INCONCLUSIVE and "مستقلة" in j["reason"]


def test_double_start_rejected():
    lab = make_lab()
    h = lab.list_by_status(lhl.CANDIDATE)[0]
    lab.start_testing(h.hyp_id)
    try:
        lab.start_testing(h.hyp_id)
        assert False
    except ValueError:
        pass


def test_causality_note_always_present():
    lab = make_lab()
    h = lab.list_by_status(lhl.CANDIDATE)[0]
    lab.start_testing(h.hyp_id)
    lab.record_test(h.hyp_id, True)
    assert "سببية" in lab.judge(h.hyp_id)["causality_note"]


def test_stats():
    lab = make_lab()
    assert lab.stats() == {lhl.CANDIDATE: 1}
