# -*- coding: utf-8 -*-
"""اختبارات نموذج محاكي القرار — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_decision_simulator_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_decision_simulator_model", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CONTEXT = {"available": {"net": True, "gpu": True, "user_ok": True}, "budget": 100, "rules": []}


def test_allow_when_all_conditions_met(mod):
    option = {"id": "run_local", "cost": 20, "requires": ["net", "gpu"], "risk": "low"}
    decision = mod.evaluate_option(option, CONTEXT)
    assert decision.outcome == "allow" and decision.reasons == ()


def test_deny_missing_requirement(mod):
    option = {"id": "run_remote", "cost": 10, "requires": ["net", "cluster"], "risk": "low"}
    decision = mod.evaluate_option(option, CONTEXT)
    assert decision.outcome == "deny"
    assert "شروط غائبة: cluster" in decision.reasons[0]


def test_deny_blocked_by_rule_beats_missing(mod):
    context = {"available": {}, "budget": 100, "rules": ["risky_thing"]}
    option = {"id": "risky_thing", "cost": 5, "requires": ["missing_thing"], "risk": "high"}
    decision = mod.evaluate_option(option, context)
    assert decision.outcome == "deny"
    assert decision.reasons[0].startswith("ممنوع")


def test_defer_over_budget_only(mod):
    option = {"id": "big_train", "cost": 150, "requires": ["net"], "risk": "medium"}
    decision = mod.evaluate_option(option, CONTEXT)
    assert decision.outcome == "defer"
    assert "تتجاوز الميزانية" in decision.reasons[0]


def test_no_budget_key_never_defers_on_cost(mod):
    context = {"available": {"net": True}, "rules": []}
    option = {"id": "cheap", "cost": 999, "requires": ["net"], "risk": "low"}
    assert mod.evaluate_option(option, context).outcome == "allow"


def test_option_validation(mod):
    with pytest.raises(mod.DecisionError):
        mod.evaluate_option({"id": "", "cost": 1, "requires": []}, CONTEXT)
    with pytest.raises(mod.DecisionError):
        mod.evaluate_option({"id": "x", "cost": -3, "requires": []}, CONTEXT)
    with pytest.raises(mod.DecisionError):
        mod.evaluate_option({"id": "x", "cost": True, "requires": []}, CONTEXT)
    with pytest.raises(mod.DecisionError):
        mod.evaluate_option({"id": "x", "cost": 1, "requires": [1], "risk": "low"}, CONTEXT)
    with pytest.raises(mod.DecisionError):
        mod.evaluate_option({"id": "x", "cost": 1, "requires": [], "risk": "huge"}, CONTEXT)


def test_context_validation(mod):
    with pytest.raises(mod.DecisionError):
        mod.evaluate_option({"id": "x", "cost": 1, "requires": []}, [])
    with pytest.raises(mod.DecisionError):
        mod.evaluate_option({"id": "x", "cost": 1, "requires": []}, {"rules": []})
    with pytest.raises(mod.DecisionError):
        mod.evaluate_option({"id": "x", "cost": 1, "requires": []},
                            {"available": {}, "rules": "not-a-list"})


def test_rank_ordering(mod):
    options = [
        {"id": "expensive_ok", "cost": 90, "requires": [], "risk": "low"},
        {"id": "cheap_ok", "cost": 5, "requires": [], "risk": "low"},
        {"id": "missing", "cost": 1, "requires": ["nope"], "risk": "low"},
        {"id": "deferred", "cost": 200, "requires": [], "risk": "low"},
    ]
    ranked = mod.rank_options(options, CONTEXT)
    outcomes = [decision.outcome for decision in ranked]
    assert outcomes == ["allow", "allow", "defer", "deny"]
    assert ranked[0].option_id == "cheap_ok" and ranked[1].option_id == "expensive_ok"


def test_rank_rejects_duplicate_ids(mod):
    options = [{"id": "same", "cost": 1, "requires": []},
               {"id": "same", "cost": 2, "requires": []}]
    with pytest.raises(mod.DecisionError):
        mod.rank_options(options, CONTEXT)
