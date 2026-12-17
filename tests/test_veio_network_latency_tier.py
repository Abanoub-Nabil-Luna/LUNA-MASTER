# -*- coding: utf-8 -*-
"""اختبارات فئة زمن الاستجابة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_network_latency_tier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_network_latency_tier", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_tiers(mod):
    assert mod.LATENCY_TIERS == ("فوري", "سريع", "عادي", "بطيء")


def test_zero_instant(mod):
    assert mod.network_latency_tier(0) == "فوري"


def test_nineteen_instant(mod):
    assert mod.network_latency_tier(19) == "فوري"


def test_twenty_fast(mod):
    assert mod.network_latency_tier(20) == "سريع"


def test_fifty_nine_fast(mod):
    assert mod.network_latency_tier(59) == "سريع"


def test_sixty_normal(mod):
    assert mod.network_latency_tier(60) == "عادي"


def test_one_nineteen_normal(mod):
    assert mod.network_latency_tier(119) == "عادي"


def test_one_twenty_slow(mod):
    assert mod.network_latency_tier(120) == "بطيء"


def test_result_from_tiers_only(mod):
    for ms in (0, 15, 40, 90, 300):
        assert mod.network_latency_tier(ms) in mod.LATENCY_TIERS


def test_reject_negative(mod):
    with pytest.raises(mod.LatencyTierError):
        mod.network_latency_tier(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.LatencyTierError):
        mod.network_latency_tier(True)


def test_reject_float(mod):
    with pytest.raises(mod.LatencyTierError):
        mod.network_latency_tier(45.5)


def test_reject_str(mod):
    with pytest.raises(mod.LatencyTierError):
        mod.network_latency_tier("40")


def test_error_is_value_error(mod):
    assert issubclass(mod.LatencyTierError, ValueError)
