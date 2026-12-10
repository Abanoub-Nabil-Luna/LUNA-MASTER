# -*- coding: utf-8 -*-
"""اختبارات LOKY-083 — ذاكرة العلاقات بين الملفات."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_file_relations as lfr  # noqa: E402


def test_feature_identity():
    assert "LOKY-083" in (lfr.__doc__ or "")


def test_pairs_count_both_directions():
    m = lfr.FileRelationsMemory()
    m.record_pair("C:/Docs/A.docx", "C:/Docs/B.xlsx")
    m.record_pair("c:\\docs\\b.xlsx", "C:/Docs/A.docx")
    assert m.related("a.docx") == [{"file": "b.xlsx", "count": 2}]


def test_invalid_pairs_rejected():
    m = lfr.FileRelationsMemory()
    assert m.record_pair("", "")["status"] == "error_invalid_pair"
    assert m.record_pair("same.txt", "SAME.txt")["status"] == "error_invalid_pair"


def test_sequence_counts_consecutive():
    m = lfr.FileRelationsMemory()
    n = m.record_sequence(["a", "b", "c", "a"])
    assert n == 3
    assert m.related("a")[0]["file"] in ("b", "c")


def test_top_pairs_sorted():
    m = lfr.FileRelationsMemory()
    for _ in range(3):
        m.record_pair("x", "y")
    m.record_pair("z", "w")
    tops = m.top_pairs(2)
    assert tops[0]["count"] == 3 and len(tops) == 2
