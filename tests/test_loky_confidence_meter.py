# -*- coding: utf-8 -*-
"""اختبارات LOKY-072 — مقياس الثقة والشك."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_confidence_meter as lcm  # noqa: E402
from loky_confidence_meter import Evidence  # noqa: E402


def test_feature_identity():
    assert "LOKY-072" in (lcm.__doc__ or "")


def test_no_evidence_is_honest():
    v = lcm.ConfidenceMeter().evaluate("ادعاء", [])
    assert v.label == "insufficient_evidence" and v.score == 0.0


def test_strong_support_confirms():
    ev = [Evidence("دليل قوي", supports=True, source_reliability=0.9, strength=0.9)]
    v = lcm.ConfidenceMeter().evaluate("x", ev)
    assert v.label == "confirmed" and v.score > 0.75


def test_contradiction_outweighs():
    meter = lcm.ConfidenceMeter()
    ev = [
        Evidence("دعم", supports=True, source_reliability=0.8, strength=0.8),
        Evidence("معارضة", supports=False, source_reliability=0.9, strength=0.9),
    ]
    v = meter.evaluate("x", ev)
    assert v.score < 0.5 and any("معارض" in d for d in v.doubt_reasons)


def test_weak_sources_flagged():
    ev = [Evidence("دليل", supports=True, source_reliability=0.1, strength=1.0)]
    v = lcm.ConfidenceMeter().evaluate("x", ev)
    assert any("ضعيف" in d for d in v.doubt_reasons)


def test_registered_source_used():
    meter = lcm.ConfidenceMeter()
    meter.register_source("ويكي", 0.95)
    ev = [Evidence("من ويكي", supports=True, source_reliability=0.95, strength=0.8)]
    assert meter.evaluate("x", ev).label == "confirmed"


def test_invalid_reliability_rejected():
    try:
        Evidence("x", supports=True, source_reliability=1.5)
        assert False, "كان يجب أن يرفض"
    except ValueError:
        pass


def test_compare_margin():
    meter = lcm.ConfidenceMeter()
    strong = [Evidence("قوي", supports=True, source_reliability=0.95, strength=0.95)]
    weak = [Evidence("ضعيف", supports=True, source_reliability=0.2, strength=0.2)]
    r = meter.compare("أ", strong, "ب", weak)
    assert r["winner"] == "أ" and r["margin"] > 0.3


def test_mid_score_is_plausible_with_reason():
    ev = [
        Evidence("دعم", supports=True, source_reliability=0.6, strength=0.6),
        Evidence("معارض", supports=False, source_reliability=0.6, strength=0.6),
    ]
    v = lcm.ConfidenceMeter().evaluate("x", ev)
    assert v.label == "plausible" and v.doubt_reasons
