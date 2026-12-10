# -*- coding: utf-8 -*-
"""اختبارات LOKY-150 — تقييم الذكاء والمهارات."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_skills_assessment as lsa  # noqa: E402


def make_assessment():
    a = lsa.SkillsAssessment()
    a.add_skill("voice", "الصوت", target_level=4)
    a.add_skill("memory", "الذاكرة", target_level=3)
    a.add_skill("vision", "الرؤية", target_level=2)
    return a


def test_feature_identity():
    assert "LOKY-150" in (lsa.__doc__ or "")


def test_level_from_spec_only():
    a = make_assessment()
    a.add_evidence("vision", lsa.EVIDENCE_SPEC, "مواصفة مكتوبة")
    assert a.get("vision").level() == 1


def test_level_progression():
    a = make_assessment()
    a.add_evidence("memory", lsa.EVIDENCE_SPEC, "مواصفة")
    assert a.get("memory").level() == 1
    a.add_evidence("memory", lsa.EVIDENCE_TEST, "اختبارات نجحت")
    assert a.get("memory").level() == 2
    a.add_evidence("memory", lsa.EVIDENCE_DEVICE, "تشغيل حقيقي")
    assert a.get("memory").level() == 4
    a.add_evidence("memory", lsa.EVIDENCE_RELEASE, "إصدار موثق")
    assert a.get("memory").level() == 5


def test_device_without_test_stays_low():
    a = make_assessment()
    a.add_evidence("voice", lsa.EVIDENCE_DEVICE, "شغال على الجهاز بلا اختبارات")
    assert a.get("voice").level() == 0


def test_gaps_and_strengths():
    a = make_assessment()
    a.add_evidence("voice", lsa.EVIDENCE_SPEC, "مواصفة")
    a.add_evidence("memory", lsa.EVIDENCE_TEST, "اختبار")
    a.add_evidence("vision", lsa.EVIDENCE_TEST, "اختبار")
    gaps = a.gaps()
    assert any(g["skill_id"] == "voice" and g["missing"] == 3 for g in gaps)
    assert any(s["skill_id"] == "memory" for s in a.strengths())


def test_overall_score_bounded():
    a = make_assessment()
    assert a.overall_score() == 0.0
    a.add_evidence("voice", lsa.EVIDENCE_SPEC, "س")
    a.add_evidence("memory", lsa.EVIDENCE_SPEC, "س")
    a.add_evidence("vision", lsa.EVIDENCE_SPEC, "س")
    assert 0.0 < a.overall_score() <= 1.0


def test_invalid_evidence_and_targets():
    a = make_assessment()
    try:
        a.add_evidence("voice", "دليل_شبح", "س")
        assert False
    except ValueError:
        pass
    try:
        a.add_skill("x", "س", target_level=9)
        assert False
    except ValueError:
        pass


def test_report_shape():
    rep = make_assessment().report()
    assert rep["skills"] == 3 and 0.0 <= rep["overall_score"] <= 1.0
    assert isinstance(rep["gaps"], list) and isinstance(rep["strengths"], list)
