# -*- coding: utf-8 -*-
"""اختبارات LOKY-081 — الإدراك الزمني والتنبؤ بسير العمل."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_temporal_perception as ltp  # noqa: E402


def make_perception():
    tp = ltp.TemporalPerception(now_fn=lambda: 0.0)
    # سير عمل متكرر: افتح → اقرأ (10 ث) → حلل (20 ث) → اكتب (30 ث)
    t = 0.0
    for _ in range(3):
        tp.observe("افتح", t); t += 2
        tp.observe("اقرأ", t); t += 10
        tp.observe("حلل", t); t += 20
        tp.observe("اكتب", t); t += 30
    return tp


def test_feature_identity():
    assert "LOKY-081" in (ltp.__doc__ or "")


def test_median_duration_ignores_outliers():
    tp = make_perception()
    tp.observe("افتح", 0.0)
    tp.observe("اقرأ", 99999.0)   # شاذ صارخ
    tp.observe("حلل", 99999.5)
    med = tp.median_duration("افتح")
    # الوسيط يبقى قريبًا من 2.0 رغم الشاذ
    assert med is not None and med <= 5.0


def test_typical_sequence():
    tp = make_perception()
    seq = tp.typical_sequence()
    assert seq == ["اقرأ", "حلل", "اكتب"] or seq[:3] == ["اقرأ", "حلل", "اكتب"]


def test_predict_next():
    tp = make_perception()
    assert tp.predict_next("افتح") == "اقرأ"
    assert tp.predict_next("اكتب") == "افتح"  # الدورة تبدأ من جديد
    assert tp.predict_next("خطوة_شبح") is None


def test_predict_eta():
    tp = make_perception()
    r = tp.predict_eta(["اقرأ"])
    assert r["remaining_steps"] == ["حلل", "اكتب"]
    assert r["eta_seconds"] == 50.0  # 20 + 30


def test_eta_all_done():
    tp = make_perception()
    r = tp.predict_eta(["افتح", "اقرأ", "حلل", "اكتب"])
    assert r["remaining_steps"] == [] and r["eta_seconds"] == 0.0


def test_unsorted_timestamps_rejected():
    tp = ltp.TemporalPerception()
    tp.observe("أ", 100.0)
    try:
        tp.observe("ب", 50.0)
        tp.step_durations()
        assert False
    except ValueError:
        pass


def test_no_clock_raises():
    tp = ltp.TemporalPerception()
    try:
        tp.observe("أ")
        assert False
    except RuntimeError:
        pass


def test_empty_perception_is_honest():
    tp = ltp.TemporalPerception()
    assert tp.typical_sequence() == []
    assert tp.median_duration("x") is None
    assert tp.predict_next("x") is None
