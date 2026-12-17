# -*- coding: utf-8 -*-
"""اختبارات veio_ping_jitter_tier — عقد تصنيف الاهتزاز محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_ping_jitter_tier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_ping_jitter_tier", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_tier_excellent(mod):
    assert mod.ping_jitter_tier(0) == "ممتاز"
    assert mod.ping_jitter_tier(5) == "ممتاز"
    assert mod.ping_jitter_tier(5.0) == "ممتاز"


def test_tier_good(mod):
    assert mod.ping_jitter_tier(5.1) == "جيد"
    assert mod.ping_jitter_tier(20) == "جيد"


def test_tier_acceptable(mod):
    assert mod.ping_jitter_tier(20.5) == "مقبول"
    assert mod.ping_jitter_tier(40) == "مقبول"


def test_tier_poor(mod):
    assert mod.ping_jitter_tier(41) == "ضعيف"
    assert mod.ping_jitter_tier(60) == "ضعيف"


def test_tier_unusable(mod):
    assert mod.ping_jitter_tier(61) == "غير صالح للمكالمات"
    assert mod.ping_jitter_tier(500) == "غير صالح للمكالمات"


def test_negative_rejected(mod):
    with pytest.raises(mod.PingJitterTierError) as ei:
        mod.ping_jitter_tier(-1)
    assert "سالبة" in str(ei.value)


def test_bool_rejected(mod):
    with pytest.raises(mod.PingJitterTierError):
        mod.ping_jitter_tier(True)


def test_non_numeric_rejected(mod):
    for bad in ("10", None, [10], {"ms": 10}):
        with pytest.raises(mod.PingJitterTierError):
            mod.ping_jitter_tier(bad)


def test_nan_inf_rejected(mod):
    for bad in (float("nan"), float("inf")):
        with pytest.raises(mod.PingJitterTierError):
            mod.ping_jitter_tier(bad)


def test_spread_basic(mod):
    assert mod.jitter_spread([10, 12, 11]) == 1.5
    assert mod.jitter_spread([50, 50, 50]) == 0.0
    assert mod.jitter_spread([3, 9]) == 6.0


def test_spread_tuple_accepted(mod):
    assert mod.jitter_spread((10, 20)) == 10.0


def test_spread_rounding(mod):
    assert mod.jitter_spread([1, 2, 4]) == 1.5


def test_spread_needs_two_samples(mod):
    with pytest.raises(mod.PingJitterTierError):
        mod.jitter_spread([10])
    with pytest.raises(mod.PingJitterTierError):
        mod.jitter_spread([])


def test_spread_not_a_list(mod):
    with pytest.raises(mod.PingJitterTierError) as ei:
        mod.jitter_spread("1020")
    assert "قائمة" in str(ei.value)


def test_spread_bad_sample(mod):
    for bad in ([1, "2"], [1, True], [1, -5], [1, float("nan")]):
        with pytest.raises(mod.PingJitterTierError):
            mod.jitter_spread(bad)
