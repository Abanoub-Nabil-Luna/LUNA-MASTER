# -*- coding: utf-8 -*-
"""اختبارات سياسة فحص الشبكة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_network_probe_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_network_probe_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def policy(mod):
    return mod.NetworkProbePolicy(["api.example.com", "*.mirror.example.com", "127.0.0.1"])


def test_allow_listed_host(policy, mod):
    decision = policy.probe("api.example.com", 443, cycle=0)
    assert decision.status == "allow"
    assert decision.retry_after == 0


def test_wildcard_subdomain(policy, mod):
    assert policy.probe("eu.mirror.example.com", 443, 0).status == "allow"
    assert policy.probe("example.com", 443, 0).status == "reject"


def test_reject_unlisted(policy, mod):
    decision = policy.probe("evil.net", 80, 0)
    assert decision.status == "reject"
    assert "خارج قائمة السماح" in decision.reason


def test_cooldown_defers_repeat(policy, mod):
    assert policy.probe("api.example.com", 443, 0).status == "allow"
    decision = policy.probe("api.example.com", 443, 1)
    assert decision.status == "deferred"
    assert decision.retry_after == 4
    # بعد انقضاء التهدئة يسمح
    assert policy.probe("api.example.com", 443, 5).status == "allow"


def test_different_port_separate_cooldown(policy, mod):
    assert policy.probe("api.example.com", 443, 0).status == "allow"
    assert policy.probe("api.example.com", 80, 0).status == "allow"


def test_cycle_quota(policy, mod):
    tight = mod.NetworkProbePolicy(["h.com"], max_per_cycle=2)
    assert tight.probe("h.com", 80, 0).status == "allow"
    assert tight.probe("h.com", 81, 0).status == "deferred"  # التهدئة أو الحد
    tight.probe("h.com", 82, 1)  # تهدئة دورة 0 لا تعيق دورة 3
    assert tight.stats()["tracked_targets"] >= 1


def test_quota_resets_new_cycle(policy, mod):
    tight = mod.NetworkProbePolicy(["h.com"], cooldown=1, max_per_cycle=1)
    assert tight.probe("h.com", 80, 0).status == "allow"
    assert tight.probe("h.com", 80, 1).status == "allow"  # تهدئة=1، دورة جديدة


def test_validate_host(mod):
    for good in ("API.Example.com", "127.0.0.1", "sub-domain.x.co"):
        assert mod.NetworkProbePolicy.validate_host(good)
    for bad in ("", "مضيف!", "a b.com", "x" * 254, "a..b"):
        with pytest.raises(mod.PolicyError):
            mod.NetworkProbePolicy.validate_host(bad)


def test_probe_validation(policy, mod):
    for bad_port in (0, 65536, -1, True, "منفذ"):
        with pytest.raises(mod.PolicyError):
            policy.probe("api.example.com", bad_port, 0)
    for bad_cycle in (-1, True, "دورة"):
        with pytest.raises(mod.PolicyError):
            policy.probe("api.example.com", 443, bad_cycle)


def test_init_validation(mod):
    for bad_hosts in ([], "api.com", [42], [""]):
        with pytest.raises(mod.PolicyError):
            mod.NetworkProbePolicy(bad_hosts)
    for bad_cooldown in (0, -1, True, "دورات"):
        with pytest.raises(mod.PolicyError):
            mod.NetworkProbePolicy(["h.com"], cooldown=bad_cooldown)


def test_decision_shape(policy, mod):
    decision = policy.probe("api.example.com", 443, 0)
    assert set(decision.to_dict()) == {"status", "reason", "retry_after"}
    assert decision.status in ("allow", "deferred", "reject")
