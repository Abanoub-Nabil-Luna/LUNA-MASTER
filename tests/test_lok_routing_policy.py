# -*- coding: utf-8 -*-
"""اختبارات محرك سياسة توجيه النماذج — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "lok_routing_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("lok_routing_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NOW = 1_766_000_000.0


def cand(provider="p1", model="m", cost=10.0, lat=1000, healthy=True):
    return mod.Candidate(provider=provider, model=model,
                         expected_cost_cents=cost, expected_latency_ms=lat,
                         healthy=healthy)


def test_rule_validation(mod):
    with pytest.raises(ValueError):
        mod.RoutingRule(name="x", action="maybe")
    with pytest.raises(ValueError):
        mod.RoutingRule(name="x", max_cost_cents=-1)
    with pytest.raises(ValueError):
        mod.RoutingRule(name="x", max_latency_ms=-5)


def test_evaluate_reject_over_cost(mod):
    rules = [mod.RoutingRule(name="budget", max_cost_cents=5.0, action="reject",
                             reason="أغلى من الميزانية")]
    ok, reason = mod.evaluate_candidates(cand(cost=7.0), rules)
    assert not ok and "الميزانية" in reason
    ok2, _ = mod.evaluate_candidates(cand(cost=3.0), rules)
    assert ok2


def test_evaluate_reject_over_latency(mod):
    rules = [mod.RoutingRule(name="fast", max_latency_ms=500, action="reject")]
    ok, reason = mod.evaluate_candidates(cand(lat=900), rules)
    assert not ok and "زمني" in reason


def test_evaluate_use_rule_wins(mod):
    rules = [mod.RoutingRule(name="prefer", required_provider="premium", action="use",
                             reason="سياسة مفضلة")]
    ok, reason = mod.evaluate_candidates(cand(provider="premium", cost=99), rules)
    assert ok and "مفضلة" in reason
    ok2, reason2 = mod.evaluate_candidates(cand(provider="cheap"), rules)
    assert ok2 and reason2.startswith("لا قواعد رفض")


def test_evaluate_default_accept(mod):
    ok, reason = mod.evaluate_candidates(cand(), [])
    assert ok and "افتراضي" in reason


def test_pick_prefers_cheapest_then_fastest(mod):
    decision = mod.pick_provider([
        cand(provider="expensive", cost=20, lat=100),
        cand(provider="cheap-slow", cost=5, lat=900),
        cand(provider="cheap-fast", cost=5, lat=300),
    ])
    assert decision.chosen.provider == "cheap-fast"
    assert decision.ok


def test_pick_skips_unhealthy_and_cooled(mod):
    book = mod.ProviderCooldownBook()
    book.record_failure("down", 403, NOW)
    decision = mod.pick_provider(
        [cand(provider="down", cost=1), cand(provider="sick", cost=1, healthy=False),
         cand(provider="fine", cost=9)],
        cooldowns=book, now=NOW + 1)
    assert decision.chosen.provider == "fine"
    rejected = dict(decision.rejected)
    assert "تحت تبريد" in rejected["down"]
    assert "غير صحي" in rejected["sick"]


def test_pick_no_candidates_reason(mod):
    empty = mod.pick_provider([])
    assert not empty.ok and empty.reason == "لا مرشحين أصلًا"
    blocked = mod.pick_provider([cand(cost=100)],
                                rules=[mod.RoutingRule(name="r", max_cost_cents=1,
                                                       action="reject")])
    assert not blocked.ok and "استُبعدوا" in blocked.reason


def test_cooldown_book_lifecycle(mod):
    book = mod.ProviderCooldownBook(default_cooldown_seconds=120)
    until = book.record_failure("p", 401, NOW)
    assert until == NOW + 120
    assert book.is_cooled("p", NOW + 1)
    assert not book.is_cooled("p", NOW + 121)
    with pytest.raises(ValueError):
        book.record_failure("p", 500, NOW)
    book.clear("p")
    assert not book.is_cooled("p", NOW)


def test_cooldown_keeps_longest_window(mod):
    book = mod.ProviderCooldownBook(default_cooldown_seconds=60)
    book.record_failure("p", 401, NOW)
    book.record_failure("p", 403, NOW + 10, cooldown_seconds=30)
    assert book.is_cooled("p", NOW + 59)
    assert not book.is_cooled("p", NOW + 61)
    history = book.history_of("p")
    assert [h["status"] for h in history] == [401, 403]


def test_cooldown_validation(mod):
    with pytest.raises(ValueError):
        mod.ProviderCooldownBook(default_cooldown_seconds=0)
    book = mod.ProviderCooldownBook()
    with pytest.raises(ValueError):
        book.record_failure(" ", 401, NOW)


def test_decision_records_losers(mod):
    decision = mod.pick_provider([cand(provider="a", cost=1), cand(provider="b", cost=2)])
    rejected = dict(decision.rejected)
    assert "أغلى" in rejected["b"]


def test_available_providers_filters_only(mod):
    book = mod.ProviderCooldownBook()
    book.record_failure("x", 401, NOW)
    assert book.available_providers(["x", "y", "z"], NOW) == ["y", "z"]
