# -*- coding: utf-8 -*-
"""اختبارات المرحلة B — محرك التعلم العلمي: BKT + ELO + إتقان موزون بالأدلة.

التركيز على الصدق: لا تقدير احتمالي دون أدلة، الإتقان بوابة صريحة،
وخريطة المتطلبات السابقة ترفض الدورات وترتب الضعف بالاعتماد الصريح.
كل الاختبارات على كود التطبيق الحقيقي — لا Mock للمحركات.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_study_suite import StudySuite  # noqa: E402
from study_bkt_engine import (DEFAULT_PARAMS, MIN_EVIDENCE, bkt_update,  # noqa: E402
                              p_known_from_history, successive_relearning)
from study_elo_engine import expected_correct, update  # noqa: E402
from study_knowledge_graph import KnowledgeGraph  # noqa: E402
from study_mastery_engine import mastery_verdict  # noqa: E402


# ---------------------------------------------------------------- BKT

def test_bkt_correct_raises_and_wrong_lowers_p_known():
    start = DEFAULT_PARAMS["p_init"]
    up = bkt_update(start, True, p_guess=DEFAULT_PARAMS["p_guess"], p_slip=DEFAULT_PARAMS["p_slip"])
    down = bkt_update(start, False, p_guess=DEFAULT_PARAMS["p_guess"], p_slip=DEFAULT_PARAMS["p_slip"])
    assert up > start > down


def test_bkt_needs_minimum_evidence_and_is_deterministic():
    assert p_known_from_history([]) is None
    assert p_known_from_history([True, True]) is None
    flags = [True, False, True, True, True]
    first = p_known_from_history(flags)
    second = p_known_from_history(list(flags))
    assert first is not None and first == second
    assert first > p_known_from_history([False, False, False])


def test_successive_relearning_streaks_and_lapses():
    result = successive_relearning([
        {"state": "independent", "correct": True},
        {"state": "independent", "correct": True},
        {"state": "independent", "correct": False},
        {"state": "hinted", "correct": True},
        {"state": "independent", "correct": True},
    ])
    assert result["streak"] == 1 and result["best_streak"] == 2 and result["lapses"] == 1


# ---------------------------------------------------------------- ELO

def test_elo_ability_and_difficulty_move_in_opposite_directions():
    ability, difficulty = update(50.0, 50.0, True)
    assert ability > 50.0 and difficulty < 50.0
    ability2, difficulty2 = update(50.0, 50.0, False)
    assert ability2 < 50.0 and difficulty2 > 50.0


def test_elo_expected_correct_is_probability():
    assert 0.0 < expected_correct(50.0, 50.0) < 1.0
    assert expected_correct(90.0, 10.0) > expected_correct(10.0, 90.0)


# ---------------------------------------------------------------- بوابة الإتقان

def _entry_with_flags(flags):
    raw = [{"state": "independent", "correct": c, "question": f"س{i}"} for i, c in enumerate(flags)]
    return {"topic": "موضوع", "subject": "مادة",
            "independent_attempts": len(flags), "independent_correct": sum(flags),
            "raw_attempts": raw, "elo_ability": 50.0, "elo_difficulty": 50.0}


def test_mastery_gate_refuses_verdict_without_evidence():
    verdict = mastery_verdict(_entry_with_flags([True, True]))
    assert verdict["p_known"] is None and verdict["mastered"] is False
    assert "غير كافية" in verdict["reasons"][0]
    assert MIN_EVIDENCE == 3


def test_mastery_gate_requires_streak_not_just_average():
    strong = mastery_verdict(_entry_with_flags([True, True, True, False, True, True, True]))
    assert strong["p_known"] is not None
    assert strong["mastered"] is (strong["p_known"] >= 0.80 and strong["evidence"]["streak"] >= 2)
    assert strong["confidence"] in ("متوسطة", "عالية")
    assert any("سلسلة" in r for r in strong["reasons"])


# ---------------------------------------------------------------- التكامل الحقيقي

def test_record_answer_updates_elo_and_profile_carries_verdict(tmp_path):
    suite = StudySuite(tmp_path)
    suite.record_answer("المشتقات", "س1", "independent", True, subject="رياضيات")
    suite.record_answer("المشتقات", "س2", "independent", True, subject="رياضيات")
    suite.record_answer("المشتقات", "س3", "independent", True, subject="رياضيات")
    topic = next(t for t in suite.learner_profile()["topics"] if t["topic"] == "المشتقات")
    assert topic["relearning"]["elo_ability"] > 50.0
    assert topic["bkt_p_known"] is not None and topic["bkt_p_known"] > 0.5
    assert topic["confidence"] == "متوسطة"
    hinted = next(t for t in suite.learner_profile()["topics"]
                  if t["topic"] == "المشتقات")
    suite.record_answer("المشتقات", "س4", "hinted", True, subject="رياضيات")
    after = next(t for t in suite.learner_profile()["topics"] if t["topic"] == "المشتقات")
    assert after["relearning"]["elo_ability"] == hinted["relearning"]["elo_ability"], \
        "الإجابة بتلميح لا تحرك قدرة ELO"


def test_two_subjects_same_topic_name_never_mix_verdicts(tmp_path):
    suite = StudySuite(tmp_path)
    for _ in range(4):
        suite.record_answer("الوراثة", "س", "independent", True, subject="أحياء")
        suite.record_answer("الوراثة", "س", "independent", False, subject="تاريخ")
    topics = {(t["subject"], t["topic"]): t for t in suite.learner_profile()["topics"]}
    assert topics[("أحياء", "الوراثة")]["bkt_p_known"] > topics[("تاريخ", "الوراثة")]["bkt_p_known"]


# ---------------------------------------------------------------- خريطة المعرفة

def test_knowledge_graph_rejects_prerequisite_cycles():
    graph = KnowledgeGraph()
    assert graph.link("م", "أ", "م", "ب", "prerequisite_of")["status"] == "linked"
    assert graph.link("م", "ب", "م", "أ", "prerequisite_of")["status"] == "cycle_rejected"


def test_knowledge_graph_study_order_puts_prerequisites_first():
    graph = KnowledgeGraph()
    graph.link("م", "الأساسيات", "م", "التفاضل", "prerequisite_of")
    graph.link("م", "التفاضل", "م", "التكامل", "prerequisite_of")
    weak = [{"subject": "م", "topic": "التكامل", "mastery": 10},
            {"subject": "م", "topic": "التفاضل", "mastery": 20},
            {"subject": "م", "topic": "الأساسيات", "mastery": 30}]
    ordered = [w["topic"] for w in graph.study_order(weak)]
    assert ordered.index("الأساسيات") < ordered.index("التفاضل") < ordered.index("التكامل")


def test_suite_persists_graph_and_orders_weak_topics(tmp_path):
    suite = StudySuite(tmp_path)
    suite.graph_link("رياضيات", "الجبر", "رياضيات", "التفاضل")
    for _ in range(3):
        suite.record_answer("الجبر", "س", "independent", False, subject="رياضيات")
        suite.record_answer("التفاضل", "س", "independent", False, subject="رياضيات")
    fresh = StudySuite(tmp_path)
    order = fresh.graph_weak_study_order()
    names = [w["topic"] for w in order]
    assert names.index("الجبر") < names.index("التفاضل")
    assert order[0]["prerequisites"] == [] and any(w["prerequisites"] for w in order)


# ---------------------------------------------------------------- المسار الحقيقي عبر harness

def test_graph_commands_reach_real_engine_through_command_router(tmp_path, monkeypatch):
    import study_harness as h
    ns, log = h.load(tmp_path, llm=None)
    ns['attachments_ref']()[:] = []
    consumed_link, _ = None, None

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command), log

    suite = ns["STUDY_SUITE"]
    for i in range(3):
        suite.record_answer("التفاضل", f"س{i}", "independent", False, subject="رياضيات")

    consumed_link, _ = run("اربط: الجبر قبل التفاضل")
    assert consumed_link and log["launched"][-1][0] == "graph_link"
    assert "متطلبًا سابقًا" in str(log["results"][-1][1])
    assert suite.graph_prerequisites("رياضيات", "التفاضل")[0]["topic"] == "الجبر", \
        "الموضوع المعروف في ملف المتعلم يُحل مادته تلقائيًا بلا تخمين"

    consumed_order, _ = run("نقاط ضعفي")
    assert consumed_order and log["launched"][-1][0] == "graph_order"
    text = str(log["results"][-1][1])
    assert "الجبر" in text and "التفاضل" in text and "المتطلبات" in text


def test_graph_cycle_command_is_honestly_rejected(tmp_path):
    import study_harness as h
    ns, log = h.load(tmp_path, llm=None)
    ns['attachments_ref']()[:] = []

    def run(command):
        for key in ("launched", "results", "errors", "chat"):
            log[key].clear()
        return ns["handle_media_study_command"](command), log

    run("اربط: الجبر قبل التفاضل")
    run("اربط: التفاضل قبل الجبر")
    assert log["errors"], "الدورة تُرفض برسالة صادقة عبر المسار الحقيقي"
    assert "دورة" in log["errors"][-1][1]
