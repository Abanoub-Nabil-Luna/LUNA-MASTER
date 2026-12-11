# -*- coding: utf-8 -*-
"""اختبارات LOKY-129 — مختبر التحقيق الرقمي."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_forensics_lab as lfl  # noqa: E402

DAY = 86400.0


def test_feature_identity():
    assert "LOKY-129" in (lfl.__doc__ or "")


def test_timeline_sorted():
    lab = lfl.ForensicsLab()
    lab.add_event(3 * DAY, "لونا", "حدث متأخر")
    lab.add_event(1 * DAY, "النظام", "حدث مبكر")
    tl = lab.timeline()
    assert tl[0]["ts"] == 1 * DAY and tl[1]["ts"] == 3 * DAY


def test_actors_involved():
    lab = lfl.ForensicsLab()
    lab.add_event(0, "أ", "س")
    lab.add_event(1, "ب", "ص")
    assert lab.actors_involved() == ["أ", "ب"]


def test_seal_and_verify_intact():
    lab = lfl.ForensicsLab()
    d = lab.seal_evidence("ev1", "محتوى الأصل")
    assert len(d) == 64
    r = lab.verify_integrity("ev1", "محتوى الأصل")
    assert r["intact"] is True


def test_verify_detects_tampering():
    lab = lfl.ForensicsLab()
    lab.seal_evidence("ev1", "الأصل")
    r = lab.verify_integrity("ev1", "الأصل المغشوش")
    assert r["intact"] is False and r["baseline_sha256"] != r["current_sha256"]


def test_double_seal_rejected():
    lab = lfl.ForensicsLab()
    lab.seal_evidence("ev1", "س")
    try:
        lab.seal_evidence("ev1", "س")
        assert False
    except ValueError:
        pass


def test_custody_requires_sealed_and_purpose():
    lab = lfl.ForensicsLab()
    try:
        lab.transfer("شبح", "أ", "ب", "غرض")
        assert False
    except ValueError:
        pass
    lab.seal_evidence("ev1", "س")
    try:
        lab.transfer("ev1", "أ", "ب", "  ")
        assert False
    except ValueError:
        pass
    lab.transfer("ev1", "أ", "ب", "مراجعة", ts=123.0)
    assert lab.custody_chain("ev1")[0]["to"] == "ب"


def test_custody_break_detection():
    lab = lfl.ForensicsLab()
    lab.seal_evidence("ev1", "س")
    lab.transfer("ev1", "النظام", "أحمد", "تحليل أولي", ts=1)
    lab.transfer("ev1", "شخص_غريب", "سارة", "تحليل ثانٍ", ts=2)
    chain = lab.custody_chain("ev1")
    assert any("كسر" in str(x) for x in chain)


def test_report_shape_and_honesty_note():
    lab = lfl.ForensicsLab()
    lab.seal_evidence("ev1", "س")
    rep = lab.investigation_report()
    assert rep["sealed_evidence"] == ["ev1"]
    assert "بشري" in rep["note"]
