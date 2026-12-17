# -*- coding: utf-8 -*-
"""اختبارات محدد نطاق البحث — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_search_scope_limiter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_search_scope_limiter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def limiter(mod):
    s = mod.SearchScopeLimiter()
    s.add_rule("docs", "include")
    s.add_rule("docs/سري", "exclude")
    return s


def test_default_include_without_match(limiter):
    decision = limiter.decide("other/folder")
    assert decision["included"] is True
    assert "الافتراضي" in decision["reason"]


def test_include_prefix(limiter):
    assert limiter.decide("docs/guides")["included"] is True


def test_longer_prefix_wins(limiter):
    decision = limiter.decide("docs/سري/ملاحظات")
    assert decision["included"] is False
    assert "exclude" in decision["reason"]


def test_exclude_ties_break(limiter, mod):
    s = mod.SearchScopeLimiter()
    s.add_rule("a/b", "include")
    s.add_rule("a/b", "exclude")
    decision = s.decide("a/b/file")
    assert decision["included"] is False  # التعادل ⇒ استثناء


def test_backslashes_and_dot_segments(limiter):
    decision = limiter.decide(".\\docs\\.\\guides")
    assert decision["path"] == "docs/guides"
    assert decision["included"] is True


def test_default_exclude_mode(mod):
    s = mod.SearchScopeLimiter(default_include=False)
    s.add_rule("src", "include")
    assert s.decide("src/app")["included"] is True
    assert s.decide("tests")["included"] is False


def test_add_rule_validation(limiter, mod):
    for bad_pattern in ("", "   ", None, 42):
        with pytest.raises(mod.ScopeError):
            limiter.add_rule(bad_pattern, "include")
    with pytest.raises(mod.ScopeError):
        limiter.add_rule("نص\u0007بمحرف", "include")
    for bad_kind in ("allow", "", None, "INCLUDE_ALL"):
        with pytest.raises(mod.ScopeError):
            limiter.add_rule("x", bad_kind)


def test_decide_validation(limiter, mod):
    for bad in (42, None, "", "نص\u0001"):
        with pytest.raises(mod.ScopeError):
            limiter.decide(bad)


def test_rules_listing(mod):
    s = mod.SearchScopeLimiter()
    s.add_rule("Docs", "INCLUDE")
    rules = s.rules()
    assert rules == [{"pattern": "docs", "kind": "include"}]
    assert s.count() == 1
