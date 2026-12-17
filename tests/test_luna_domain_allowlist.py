# -*- coding: utf-8 -*-
"""اختبارات قائمة النطاقات المسموحة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_domain_allowlist.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_domain_allowlist", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_exact_match(mod):
    gate = mod.DomainGate(allowed=("veio.example.net",))
    assert gate.decide("veio.example.net")["allowed"] is True
    assert gate.decide("other.example.net")["reason"] == "default-deny"


def test_wildcard_single_label(mod):
    gate = mod.DomainGate(allowed=("*.example.net",))
    assert gate.decide("api.example.net")["allowed"] is True
    assert gate.decide("deep.sub.example.net")["reason"] == "default-deny"
    assert gate.decide("example.net")["reason"] == "default-deny"


def test_case_insensitive(mod):
    gate = mod.DomainGate(allowed=("Veio.Example.NET",))
    assert gate.decide("VEIO.example.NET")["allowed"] is True


def test_blacklist_beats_allowlist(mod):
    gate = mod.DomainGate(allowed=("*.example.net",), denied=("evil.example.net",))
    assert gate.decide("evil.example.net")["allowed"] is False
    assert gate.decide("evil.example.net")["reason"] == "blacklist"
    assert gate.decide("good.example.net")["allowed"] is True


def test_empty_gate_default_denies(mod):
    gate = mod.DomainGate()
    assert gate.decide("anything.net")["reason"] == "default-deny"


def test_gate_from_requires_allowlist(mod):
    with pytest.raises(mod.AllowlistError):
        mod.gate_from([], [])
    gate = mod.gate_from(["a.com"], ["b.com"])
    assert gate.decide("a.com")["allowed"] is True


def test_domain_validation(mod):
    for bad in ("", "justdomain", "https://x.com", "x.com/path", "x.com:8080", "a..b", "*",):
        with pytest.raises(mod.AllowlistError):
            mod.DomainGate(allowed=(bad,))


def test_partial_star_rejected(mod):
    for bad in ("*.co*m", "x*.com", "a.*b.c"):
        with pytest.raises(mod.AllowlistError):
            mod.DomainGate(allowed=(bad,))


def test_double_star_rejected(mod):
    with pytest.raises(mod.AllowlistError):
        mod.DomainGate(allowed=("*.*.com",))


def test_pattern_length_must_align(mod):
    gate = mod.DomainGate(allowed=("*.example.net",))
    assert gate.decide("a.b.example.net")["reason"] == "default-deny"


def test_decide_validates_domain(mod):
    gate = mod.DomainGate(allowed=("x.com",))
    with pytest.raises(mod.AllowlistError):
        gate.decide("https://x.com")
    with pytest.raises(mod.AllowlistError):
        gate.decide("")
