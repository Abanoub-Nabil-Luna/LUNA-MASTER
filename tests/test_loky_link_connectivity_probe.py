# -*- coding: utf-8 -*-
"""اختبارات فاحص الاتصال — pytest محلي خالص."""

import pytest

from modules.core.loky_link_connectivity_probe import (
    ConnectivityError,
    classify_rtt,
    probe_plan,
    validate_endpoint,
)


def test_endpoint_localhost_only():
    assert validate_endpoint("127.0.0.1", 8765)["valid"] is True
    assert validate_endpoint("localhost", 9000)["valid"] is True
    r = validate_endpoint("192.168.1.7", 8765)
    assert r["valid"] is False and "محلي فقط" in r["reason"]
    r2 = validate_endpoint("example.com", 443)
    assert r2["valid"] is False
    r3 = validate_endpoint("127.0.0.1", 80)
    assert r3["valid"] is False and "المنفذ" in r3["reason"]
    r4 = validate_endpoint("127.0.0.1", "abc")
    assert r4["valid"] is False and "غير رقمي" in r4["reason"]


def test_probe_plans():
    assert probe_plan("up")["probe_after_ms"] == 30_000
    assert probe_plan("degraded")["probe_after_ms"] == 10_000
    d1 = probe_plan("down")
    assert d1["probe_after_ms"] == 2_000   # 1000×2
    d2 = probe_plan("down", 20_000)
    assert d2["probe_after_ms"] == 40_000
    d3 = probe_plan("down", 50_000)
    assert d3["probe_after_ms"] == 60_000  # سقف
    with pytest.raises(ConnectivityError):
        probe_plan("bogus")


def test_rtt_classification():
    assert classify_rtt(1) == "ممتاز"
    assert classify_rtt(20) == "جيد"
    assert classify_rtt(300) == "بطيء"
    assert classify_rtt(900) == "ضعيف جدًا"
    with pytest.raises(ConnectivityError):
        classify_rtt(-1)
    with pytest.raises(ConnectivityError):
        classify_rtt("x")
