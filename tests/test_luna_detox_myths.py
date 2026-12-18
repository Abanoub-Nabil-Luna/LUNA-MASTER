"""اختبارات luna_detox_myths — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_detox_myths import (
    claim_report,
    is_myth,
    natural_detox_organs,
    safety_score,
    verdict,
)


def test_verdict():
    assert verdict("flush_toxins") == "myth"
    assert verdict("hydration") == "true"
    try:
        verdict("magic_weight_loss")
        assert False
    except KeyError:
        pass


def test_is_myth():
    assert is_myth("flush_toxins") is True
    assert is_myth("hydration") is False
    assert is_myth("cure_disease") is True


def test_natural_detox_organs():
    assert natural_detox_organs() == ["kidneys", "liver", "lungs", "skin"]


def test_claim_report():
    claims = ["hydration", "flush_toxins", "fullness"]
    report = claim_report(claims)
    assert report["facts"] == ["hydration", "fullness"]
    assert report["myths"] == ["flush_toxins"]
    try:
        claim_report([])
        assert False
    except ValueError:
        pass


def test_safety_score():
    assert safety_score(["hydration", "flush_toxins"]) == 50.0
    assert safety_score(["hydration", "fullness"]) == 100.0
    assert safety_score(["flush_toxins"]) == 0.0
