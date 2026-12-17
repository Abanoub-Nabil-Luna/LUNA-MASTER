# -*- coding: utf-8 -*-
"""اختبارات سياسة تلخيص الإشعارات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_notification_digest_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_notification_digest_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_critical_and_high_immediate(mod):
    policy = mod.NotificationDigestPolicy()
    assert policy.decide("critical")["action"] == "immediate"
    assert policy.decide("HIGH")["action"] == "immediate"
    assert policy.deferred_count == 0


def test_normal_and_low_defer(mod):
    policy = mod.NotificationDigestPolicy()
    assert policy.decide("normal")["action"] == "defer"
    assert policy.decide("low")["action"] == "defer"
    assert policy.deferred_count == 2


def test_flush_when_limit_reached(mod):
    policy = mod.NotificationDigestPolicy(digest_limit=3)
    policy.decide("normal")
    policy.decide("normal")
    decision = policy.decide("low")
    assert decision["action"] == "flush_then_defer"
    assert policy.deferred_count == 1


def test_flush_manual(mod):
    policy = mod.NotificationDigestPolicy()
    policy.decide("normal")
    policy.decide("normal")
    policy.decide("normal")
    assert policy.flush() == 3
    assert policy.deferred_count == 0
    assert policy.flush() == 0


def test_case_insensitive_priority(mod):
    policy = mod.NotificationDigestPolicy()
    assert policy.decide("  Normal ")["action"] == "defer"


def test_decide_validation(mod):
    policy = mod.NotificationDigestPolicy()
    for bad in ("urgent", "", None, 42):
        with pytest.raises(mod.DigestError):
            policy.decide(bad)


def test_init_validation(mod):
    for bad in (0, 51, True, "ثمانية", 2.5):
        with pytest.raises(mod.DigestError):
            mod.NotificationDigestPolicy(digest_limit=bad)


def test_stats_shape(mod):
    policy = mod.NotificationDigestPolicy(digest_limit=5)
    policy.decide("normal")
    stats = policy.stats()
    assert stats == {"limit": 5, "deferred": 1,
                     "immediate_priorities": ["critical", "high"]}


def test_defer_count_in_decisions(mod):
    policy = mod.NotificationDigestPolicy()
    first = policy.decide("normal")
    second = policy.decide("normal")
    assert first["deferred_count"] == 1
    assert second["deferred_count"] == 2
