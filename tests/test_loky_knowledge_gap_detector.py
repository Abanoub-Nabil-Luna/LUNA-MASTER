# -*- coding: utf-8 -*-
"""اختبارات LOKY-115 — كاشف الفجوات المعرفية."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_knowledge_gap_detector as lkg  # noqa: E402


def make_detector(now=1_000_000.0, stale=86_400.0):
    idx = lkg.KnowledgeIndex(
        topics={
            "صوت": [lkg.Fact("الميكروفون الافتراضي هو الأساس", updated_at=now - 100)],
            "شبكة": [],  # موضوع فارغ
            "ذاكرة": [
                lkg.Fact("الذاكرة تُخزن محليًا فقط", updated_at=now - 200_000),  # قديمة
                lkg.Fact("النسخ السحابية ممنوعة", updated_at=now - 50),
            ],
        },
        open_questions=["كيف نتعامل مع الملفات المشفرة؟"],
    )
    return lkg.KnowledgeGapDetector(idx, now_fn=lambda: now, staleness_seconds=stale)


def test_feature_identity():
    assert "LOKY-115" in (lkg.__doc__ or "")


def test_empty_topics_found():
    assert make_detector().empty_topics() == ["شبكة"]


def test_stale_facts_with_age():
    out = make_detector().stale_facts()
    assert len(out) == 1
    assert out[0]["topic"] == "ذاكرة" and out[0]["age_seconds"] > 86_400


def test_contradiction_by_literal_negation():
    d = make_detector()
    d._index.topics["ذاكرة"].append(
        lkg.Fact("ليس النسخ السحابية ممنوعة", updated_at=1.0)
    )
    cons = d.contradictions()
    assert len(cons) == 1 and cons[0]["topic"] == "ذاكرة"


def test_no_false_contradictions():
    cons = make_detector().contradictions()
    assert cons == []


def test_unanswered_questions():
    assert make_detector().unanswered_questions() == ["كيف نتعامل مع الملفات المشفرة؟"]


def test_gap_report_counts():
    rep = make_detector().gap_report()
    assert rep["topics_total"] == 3
    assert rep["gap_count"] == 1 + 1 + 0 + 1  # فارغ + قديم + تناقضات + أسئلة


def test_invalid_staleness_rejected():
    try:
        lkg.KnowledgeGapDetector(lkg.KnowledgeIndex(), now_fn=lambda: 0, staleness_seconds=0)
        assert False
    except ValueError:
        pass
