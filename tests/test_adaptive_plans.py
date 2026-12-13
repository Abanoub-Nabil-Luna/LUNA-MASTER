# -*- coding: utf-8 -*-
"""المرحلة د — الخطط التكيفية: أولوية حسب الوزن والضعف والأخطاء، وتبعيات، وميزانية وقت."""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "modules" / "study"))

from loky_study_suite import StudySuite  # noqa: E402

SOON = (date.today() + timedelta(days=20)).isoformat()


def _day_tasks(plan):
    tasks = {}
    for item in plan["schedule"]:
        tasks.setdefault(item["date"], []).append(item)
    return tasks


def test_weak_topic_comes_first(tmp_path):
    suite = StudySuite(tmp_path)
    suite.record_answer("التكامل", "س1", "independent", False)
    suite.record_answer("التكامل", "س2", "independent", False)
    suite.record_answer("الجبر الخطي", "س1", "independent", True)
    suite.record_answer("الجبر الخطي", "س2", "independent", True)
    plan = suite.create_adaptive_plan("رياضيات", ["الجبر الخطي", "التكامل"], SOON, 60)
    teaching = [x for x in plan["schedule"] if x["kind"] == "تعلم وفهم"]
    assert teaching[0]["topic"] == "التكامل"
    assert teaching[0]["priority"] > teaching[1]["priority"]


def test_exam_weight_overrides_mastery(tmp_path):
    suite = StudySuite(tmp_path)
    suite.record_answer("ميكانيكا", "س1", "independent", True)
    suite.record_answer("بصريات", "س1", "independent", False)
    plan = suite.create_adaptive_plan("فيزياء", ["ميكانيكا", "بصريات"], SOON, 60,
                                      weights={"ميكانيكا": 5.0})
    teaching = [x for x in plan["schedule"] if x["kind"] == "تعلم وفهم"]
    assert teaching[0]["topic"] == "ميكانيكا"


def test_dependencies_schedule_prerequisite_first(tmp_path):
    suite = StudySuite(tmp_path)
    plan = suite.create_adaptive_plan("رياضيات", ["التكامل", "الحدود", "الاشتقاق"], SOON, 60,
                                      dependencies={"الاشتقاق": ["الحدود"], "التكامل": ["الاشتقاق"]})
    days = {}
    for item in plan["schedule"]:
        if item["kind"] == "تعلم وفهم":
            for name in item["topic"].split(" + "):
                days[name] = item["date"]
    assert days["الحدود"] <= days["الاشتقاق"] <= days["التكامل"]


def test_daily_time_budget_is_respected(tmp_path):
    suite = StudySuite(tmp_path)
    topics = [f"موضوع {i}" for i in range(12)]
    plan = suite.create_adaptive_plan("عام", topics, SOON, 45)
    for day, tasks in _day_tasks(plan).items():
        assert sum(t["duration_minutes"] for t in tasks) <= 45 + (15 if day == date.today().isoformat() else 0)


def test_review_reserve_and_due_cards_block(tmp_path):
    pytest.importorskip("fsrs")
    suite = StudySuite(tmp_path)
    source = suite.import_source("فيزياء", "القوة تساوي الكتلة في التسارع. " * 12)
    cards = suite.generate_flashcards(source["id"], count=4)
    assert cards
    plan = suite.create_adaptive_plan("فيزياء", ["حركة", "طاقة"], SOON, 60)
    kinds = {x["kind"] for x in plan["schedule"]}
    assert "مراجعة" in kinds
    card_blocks = [x for x in plan["schedule"] if x["kind"] == "مراجعة بطاقات"]
    assert card_blocks and card_blocks[0]["date"] == date.today().isoformat()
    assert plan["due_cards"] >= 1
    first_teaching = next(x for x in plan["schedule"] if x["kind"] == "تعلم وفهم")
    assert first_teaching["duration_minutes"] == 45


def test_every_topic_appears_in_plan_even_when_days_are_few(tmp_path):
    suite = StudySuite(tmp_path)
    soon = (date.today() + timedelta(days=3)).isoformat()
    topics = [f"موضوع {i}" for i in range(6)]
    plan = suite.create_adaptive_plan("عام", topics, soon, 60)
    teaching_text = " ".join(x["topic"] for x in plan["schedule"] if x["kind"] == "تعلم وفهم")
    for topic in topics:
        assert topic in teaching_text
    for day, tasks in _day_tasks(plan).items():
        teaching = [t for t in tasks if t["kind"] == "تعلم وفهم"]
        assert len(teaching) <= 1


def test_invalid_inputs_rejected(tmp_path):
    suite = StudySuite(tmp_path)
    with pytest.raises(ValueError):
        suite.create_adaptive_plan("عام", ["موضوع"], "2020-01-01")
    with pytest.raises(ValueError):
        suite.create_adaptive_plan("عام", [], SOON)
