# -*- coding: utf-8 -*-
"""اختبارات سياسة مؤشر الترتيب — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_sort_indicator_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_sort_indicator_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_click_cycle_single_column(mod):
    policy = mod.SortIndicatorPolicy()
    assert policy.click("الاسم")["direction"] == "asc"
    assert policy.click("الاسم")["direction"] == "desc"
    assert policy.click("الاسم")["direction"] == "none"
    assert policy.indicator("الاسم") == ""


def test_indicators_arrows(mod):
    policy = mod.SortIndicatorPolicy()
    policy.click("السعر")
    assert policy.indicator("السعر") == "↑"
    policy.click("السعر")
    assert policy.indicator("السعر") == "↓"


def test_single_mode_resets_previous_column(mod):
    policy = mod.SortIndicatorPolicy()
    policy.click("أ")
    policy.click("ب")
    assert policy.indicator("أ") == ""
    assert policy.indicator("ب") == "↑"


def test_multi_mode_keeps_priority(mod):
    policy = mod.SortIndicatorPolicy(multi_sort=True)
    policy.click("أ")
    policy.click("ب")
    decision = policy.click("ج")
    assert decision["active"] == ["ج", "ب", "أ"]


def test_multi_mode_cap(mod):
    policy = mod.SortIndicatorPolicy(multi_sort=True, max_multi=2)
    policy.click("أ")
    policy.click("ب")
    policy.click("ج")
    assert policy.indicator("أ") == ""
    assert policy.indicator("ج") == "↑"


def test_reclick_same_column_moves_priority_front(mod):
    policy = mod.SortIndicatorPolicy(multi_sort=True)
    policy.click("أ")
    policy.click("ب")
    decision = policy.click("أ")
    assert decision["direction"] == "desc"
    assert decision["active"] == ["أ", "ب"]


def test_click_validation(mod):
    policy = mod.SortIndicatorPolicy()
    for bad in ("", "   ", None, 42):
        with pytest.raises(mod.SortError):
            policy.click(bad)
    with pytest.raises(mod.SortError):
        policy.indicator(None)


def test_init_validation(mod):
    with pytest.raises(mod.SortError):
        mod.SortIndicatorPolicy(multi_sort="نعم")
    for bad in (0, 6, True, "ثلاثة"):
        with pytest.raises(mod.SortError):
            mod.SortIndicatorPolicy(max_multi=bad)


def test_constants(mod):
    assert mod.DIRECTIONS == ("none", "asc", "desc")
    assert mod.NEXT_DIRECTION["asc"] == "desc"
