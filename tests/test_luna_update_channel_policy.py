# -*- coding: utf-8 -*-
"""اختبارات سياسة قنوات التحديث — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_update_channel_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_update_channel_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_older_candidate_is_noop(mod):
    decision = mod.decide_update("2.3.0", "2.2.9", "stable", "stable")
    assert decision.action == "noop" and "ليس أحدث" in decision.reason


def test_same_candidate_is_noop(mod):
    decision = mod.decide_update("2.3.0", "2.3.0", "stable", "stable")
    assert decision.action == "noop"


def test_newer_same_channel_offers(mod):
    decision = mod.decide_update("2.3.0", "2.4.0", "stable", "stable")
    assert decision.action == "offer"
    assert decision.candidate.triple == (2, 4, 0)
    assert decision.to_dict()["channel"] == "stable"


def test_semantic_ordering_not_lexical(mod):
    # 2.10.0 أحدث من 2.9.0 رقميًا لا نصيًا
    assert mod.decide_update("2.9.0", "2.10.0", "stable", "stable").action == "offer"
    assert mod.decide_update("2.10.0", "2.9.0", "stable", "stable").action == "noop"


def test_cross_channel_blocked_by_default(mod):
    decision = mod.decide_update("2.3.0", "3.0.0-night", "stable", "nightly")
    assert decision.action == "blocked" and "عبور قنوات" in decision.reason


def test_cross_channel_allowed_explicitly(mod):
    decision = mod.decide_update("2.3.0", "3.0.0", "stable", "beta", allow_cross_channel=True)
    assert decision.action == "offer"


def test_invalid_versions_rejected(mod):
    for current, candidate in (("اثنان", "2.0.0"), ("2.0", "2.0.0"), ("2.0.0.1", "2.0.0"),
                               ("v2.0.0", "2.0.0"), ("2.0.0", "")):
        with pytest.raises(mod.UpdateError):
            mod.decide_update(current, candidate, "stable", "stable")


def test_invalid_channels_rejected(mod):
    with pytest.raises(mod.UpdateError):
        mod.decide_update("2.0.0", "2.1.0", "dev", "stable")
    with pytest.raises(mod.UpdateError):
        mod.decide_update("2.0.0", "2.1.0", "stable", "نسخة")


def test_invalid_gap_rejected(mod):
    with pytest.raises(mod.UpdateError):
        mod.decide_update("2.0.0", "2.1.0", "stable", "stable", min_gap_seconds=-5)


def test_invalid_last_update_rejected(mod):
    with pytest.raises(mod.UpdateError):
        mod.decide_update("2.0.0", "2.1.0", "stable", "stable", last_update_iso="تالف")


def test_version_info_str(mod):
    info = mod._parse_version("1.2.3", "beta", "اختبار")
    assert str(info) == "1.2.3" and info.channel == "beta"
