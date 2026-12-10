# -*- coding: utf-8 -*-
"""اختبارات LOKY-079 — سجل تجارب المستخدم."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_user_experiment_log as lul  # noqa: E402


def make_log(min_sample=8):
    log = lul.UserExperimentLog(min_sample=min_sample)
    log.start("e1", "أي رد أسرع فهماً؟", "الرد الطويل", "الرد المختصر")
    return log


def test_feature_identity():
    assert "LOKY-079" in (lul.__doc__ or "")


def test_record_and_stats():
    log = make_log()
    for _ in range(4):
        log.record("e1", "الرد الطويل", True)
        log.record("e1", "الرد المختصر", False)
    s = log.stats("e1")
    assert s["sample"] == 8
    assert s["الرد الطويل"]["success_rate"] == 1.0
    assert s["الرد المختصر"]["success_rate"] == 0.0


def test_unknown_variant_rejected():
    log = make_log()
    try:
        log.record("e1", "متغير شبح", True)
        assert False
    except ValueError:
        pass


def test_decide_insufficient_sample():
    log = make_log(min_sample=10)
    for _ in range(5):
        log.record("e1", "الرد الطويل", True)
    d = log.decide("e1")
    assert d["decision"] == "insufficient_sample" and d["keep"] == "الرد الطويل"


def test_decide_switch_to_b():
    log = make_log(min_sample=8)
    for _ in range(8):
        log.record("e1", "الرد الطويل", False)
        log.record("e1", "الرد المختصر", True)
    d = log.decide("e1")
    assert d["decision"] == "switch_to_b" and d["keep"] == "الرد المختصر"


def test_decide_keep_a_on_tie():
    log = make_log(min_sample=8)
    for _ in range(8):
        log.record("e1", "الرد الطويل", True)
        log.record("e1", "الرد المختصر", True)
    d = log.decide("e1")
    assert d["decision"] == "keep_a"


def test_wilson_interval():
    log = make_log()
    for _ in range(8):
        log.record("e1", "الرد الطويل", True)
    lo, hi = log.wilson_interval("e1", "الرد الطويل")
    assert 0.6 < lo <= 1.0 and hi == 1.0
    assert log.wilson_interval("e1", "الرد المختصر") is None


def test_finished_list_and_duplicates():
    log = make_log(min_sample=2)
    log.start("e2", "س", "أ", "ب")
    log.record("e1", "الرد الطويل", True)
    log.record("e1", "الرد الطويل", True)
    assert log.finished_experiments() == ["e1"]
    try:
        log.start("e1", "س", "أ", "ب")
        assert False
    except ValueError:
        pass
