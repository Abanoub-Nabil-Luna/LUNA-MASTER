# -*- coding: utf-8 -*-
"""اختبارات LOKY-097 — الاستنتاج عبر الخبرات."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_experience_reasoning as ler  # noqa: E402
from loky_experience_reasoning import Case


def make_reasoner():
    r = ler.ExperienceReasoner()
    r.add_case(Case("c1", {"نوع": "صوت", "طول": "قصير"}, "استخدم الرد المختصر", "فهم أسرع", True))
    r.add_case(Case("c2", {"نوع": "صوت", "طول": "قصير"}, "استخدم الرد المختصر", "فهم أسرع", True))
    r.add_case(Case("c3", {"نوع": "نص", "طول": "طويل"}, "استخدم الرد التفصيلي", "رضا", True))
    r.add_case(Case("c4", {"نوع": "نص", "طول": "قصير"}, "استخدم الرد التفصيلي", "إرهاق", False))
    return r


def test_feature_identity():
    assert "LOKY-097" in (ler.__doc__ or "")


def test_similarity_same_and_different():
    r = ler.ExperienceReasoner()
    a = {"نوع": "صوت", "طول": "قصير"}
    assert r.similarity(a, a) == 1.0
    assert r.similarity(a, {"نوع": "نص", "طول": "طويل"}) == 0.0
    assert r.similarity(a, {"نوع": "صوت", "طول": "طويل"}) == 0.5


def test_empty_features_rejected():
    r = ler.ExperienceReasoner()
    try:
        r.add_case(Case("x", {}, "فعل", "نتيجة", True))
        assert False
    except ValueError:
        pass


def test_retrieve_ranks_by_similarity():
    r = make_reasoner()
    sims = r.retrieve({"نوع": "صوت", "طول": "قصير"})
    assert sims[0][0] in ("c1", "c2") and sims[0][1] == 1.0
    assert len(sims) >= 2


def test_suggest_picks_successful_action():
    r = make_reasoner()
    s = r.suggest({"نوع": "صوت", "طول": "قصير"})
    assert s is not None and s.action == "استخدم الرد المختصر"
    assert s.confidence > 0.5 and not s.low_evidence


def test_suggest_none_when_no_similar():
    r = make_reasoner()
    assert r.suggest({"مجال": "شبه_غريب_جداً"}) is None


def test_low_evidence_flagged():
    r = ler.ExperienceReasoner()
    r.add_case(Case("c1", {"نوع": "صوت"}, "فعل أ", "نت", True))
    s = r.suggest({"نوع": "صوت"})
    assert s is not None and s.low_evidence is True and s.evidence_count == 1


def test_feedback_learning_improves_evidence():
    r = ler.ExperienceReasoner()
    r.add_case(Case("c1", {"نوع": "صوت"}, "فعل أ", "نت", True))
    s1 = r.suggest({"نوع": "صوت"})
    assert s1.low_evidence
    r.record_feedback(Case("c2", {"نوع": "صوت"}, "فعل أ", "نت", True))
    s2 = r.suggest({"نوع": "صوت"})
    assert s2.low_evidence is False and s2.evidence_count == 2


def test_duplicate_case_rejected():
    r = make_reasoner()
    try:
        r.add_case(Case("c1", {"نوع": "صوت"}, "فعل", "نت", True))
        assert False
    except ValueError:
        pass
