# -*- coding: utf-8 -*-
"""اختبارات LOKY-061 — التعلم من التصحيحات."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_correction_learning as lcl  # noqa: E402


def test_feature_identity():
    assert "LOKY-061" in (lcl.__doc__ or "")


def test_add_and_reject_invalid():
    c = lcl.CorrectionLearner()
    assert c.add_correction("صحلت", "صححت")["status"] == "ok"
    assert c.add_correction("نفس", "نفس")["status"] == "error_invalid_pair"
    assert c.add_correction("", "x")["status"] == "error_invalid_pair"
    assert c.stats()["pairs"] == 1


def test_find_near_match():
    c = lcl.CorrectionLearner()
    c.add_correction("افتح الملف المشروع", "افتح ملف المشروع")
    out = c.find_correction("افتح الملف المشروع")
    assert out["status"] == "ok" and out["corrected"] == "افتح ملف المشروع"


def test_dissimilar_is_no_match():
    c = lcl.CorrectionLearner()
    c.add_correction("افتح الملف", "افتح المستند")
    assert c.find_correction("احسب الجيب التمام")["status"] == "no_match"


def test_threshold_is_explicit():
    c = lcl.CorrectionLearner(threshold=0.99)
    c.add_correction("افتح الملف", "افتح المستند")
    assert c.find_correction("افتح الملف")["status"] == "no_match"
