# -*- coding: utf-8 -*-
"""اختبارات سياسة نغمات التنبيه — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_sound_cue_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_sound_cue_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def policy(mod):
    return mod.SoundCuePolicy()


def test_normal_play(policy):
    decision = policy.decide("success", 0)
    assert decision["action"] == "play"
    assert decision["reason"] == "مسموح"


def test_cooldown_suppresses_repeat(policy):
    policy.decide("success", 0)
    decision = policy.decide("success", 1)
    assert decision["action"] == "suppressed"
    assert decision["cooldown_left"] == 2
    # بعد انقضاء التهدئة (3 دورات) يسمح
    assert policy.decide("success", 3)["action"] == "play"


def test_cooldowns_differ_per_event(policy):
    policy.decide("error", 0)
    assert policy.decide("error", 1)["action"] == "play"  # تهدئة error=1
    policy.decide("info", 0)
    assert policy.decide("info", 1)["action"] == "suppressed"  # تهدئة info=10


def test_mute_blocks_non_critical(policy, mod):
    quiet = mod.SoundCuePolicy(muted=True)
    assert quiet.decide("info", 0)["action"] == "suppressed"
    assert quiet.decide("success", 0)["reason"] == "الوضع الصامت مفعّل"


def test_mute_passes_critical_error(policy, mod):
    quiet = mod.SoundCuePolicy(muted=True)
    decision = quiet.decide("error", 0, critical=True)
    assert decision["action"] == "play"
    assert "حرج" in decision["reason"]


def test_queue_full_passes_when_muted(mod):
    quiet = mod.SoundCuePolicy(muted=True)
    assert quiet.decide("queue_full", 0)["action"] == "suppressed"  # الصمت يشملها
    # لكن بلا صمت تمر عاديًا
    assert mod.SoundCuePolicy().decide("queue_full", 0)["action"] == "play"


def test_critical_error_separate_cooldown(policy):
    policy.decide("error", 0, critical=True)
    assert policy.decide("error", 0)["action"] == "play"  # مسار منفصل
    assert policy.decide("error", 1, critical=True)["action"] == "suppressed"


def test_cooldown_scale(mod):
    scaled = mod.SoundCuePolicy(cooldown_scale=2)
    scaled.decide("success", 0)
    decision = scaled.decide("success", 3)
    assert decision["action"] == "suppressed"  # 3*2=6 دورات


def test_decide_validation(policy, mod):
    for bad_event in ("boom", "", 42, None):
        with pytest.raises(mod.CueError):
            policy.decide(bad_event, 0)
    for bad_cycle in (-1, True, "دورة", 1.5):
        with pytest.raises(mod.CueError):
            policy.decide("info", bad_cycle)
    with pytest.raises(mod.CueError):
        policy.decide("info", 0, critical="نعم")


def test_init_validation(mod):
    with pytest.raises(mod.CueError):
        mod.SoundCuePolicy(muted="نعم")
    for bad_scale in (0, 11, True, "مرتين"):
        with pytest.raises(mod.CueError):
            mod.SoundCuePolicy(cooldown_scale=bad_scale)


def test_set_muted_and_stats(policy, mod):
    policy.set_muted(True)
    assert policy.muted is True
    with pytest.raises(mod.CueError):
        policy.set_muted(1)
    stats = policy.stats()
    assert set(stats) == {"muted", "cooldown_scale", "tracked_cues", "known_events"}
    assert stats["known_events"] == 5
