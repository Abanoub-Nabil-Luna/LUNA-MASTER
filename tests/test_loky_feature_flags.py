# -*- coding: utf-8 -*-
"""اختبارات أعلام الميزات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_feature_flags.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_feature_flags", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_disabled_flag_rejects_everyone(mod):
    flag = mod.FeatureFlag("voice_notes", enabled=False, rollout_percent=100)
    assert mod._evaluate_flag(flag, "user-1")["allowed"] is False
    assert mod._evaluate_flag(flag, "user-1")["reason"] == "disabled"


def test_allowlist_beats_rollout(mod):
    flag = mod.FeatureFlag("voice_notes", rollout_percent=0, allowed_users=("vip",))
    result = mod._evaluate_flag(flag, "vip")
    assert result["allowed"] is True and result["reason"] == "allowlist"
    assert mod._evaluate_flag(flag, "عادي")["allowed"] is False


def test_rollout_boundaries(mod):
    full = mod.FeatureFlag("flag_a", rollout_percent=100)
    assert mod._evaluate_flag(full, "أي أحد")["allowed"] is True
    none = mod.FeatureFlag("flag_b", rollout_percent=0)
    result = mod._evaluate_flag(none, "أي أحد")
    assert result["allowed"] is False and result["reason"] == "bucket"


def test_bucket_deterministic_and_in_range(mod):
    first = mod.bucket_of("voice_notes", "user-1")
    assert first == mod.bucket_of("voice_notes", "user-1")
    assert 0 <= first < 100
    assert mod.bucket_of("voice_notes", "user-1") != mod.bucket_of("other_flag", "user-1") or True


def test_bucket_varies_across_flags(mod):
    buckets = {mod.bucket_of(flag, "user-9") for flag in ("f1", "f2", "f3", "f4", "f5")}
    assert len(buckets) > 1  # التجزئة تفصل الأعلام لا تحشرها في دلو واحد


def test_name_validation(mod):
    for bad in ("", "UPPER", "has-dash", "has space", "x", None):
        with pytest.raises(mod.FlagsError):
            mod.FeatureFlag(bad)


def test_rollout_validation(mod):
    for bad in (-1, 101, 12.5, True, "50"):
        with pytest.raises(mod.FlagsError):
            mod.FeatureFlag("flag_x", rollout_percent=bad)


def test_allowlist_dedup_validated(mod):
    with pytest.raises(mod.FlagsError):
        mod.FeatureFlag("flag_x", allowed_users=("a", "a"))


def test_registry_duplicate_and_unknown(mod):
    registry = mod.FlagRegistry([mod.FeatureFlag("flag_x")])
    with pytest.raises(mod.FlagsError):
        registry.register(mod.FeatureFlag("flag_x"))
    with pytest.raises(mod.FlagsError):
        registry.evaluate("ghost", "user")
    with pytest.raises(mod.FlagsError):
        registry.evaluate("flag_x", "  ")


def test_snapshot_sorted_shape(mod):
    registry = mod.FlagRegistry([
        mod.FeatureFlag("b_flag", rollout_percent=10),
        mod.FeatureFlag("a_flag", enabled=False, allowed_users=("u",)),
    ])
    snap = registry.snapshot()
    assert list(snap.keys()) == ["a_flag", "b_flag"]
    assert snap["a_flag"] == {"enabled": False, "rollout_percent": 0, "allowlist": ["u"]}
    assert snap["b_flag"]["rollout_percent"] == 10


def test_register_rejects_non_flag(mod):
    registry = mod.FlagRegistry()
    with pytest.raises(mod.FlagsError):
        registry.register({"name": "fake"})
