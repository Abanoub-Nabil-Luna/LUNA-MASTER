from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from luna_avatar_behavior import LunaAvatarBehaviorEngine  # noqa: E402


def test_reduced_idle_profile_lowers_ambient_motion_without_disabling_behavior():
    engine = LunaAvatarBehaviorEngine()
    engine.set_performance_budget(idle_motion="reduced", viseme_smoothing_ms=70)

    assert engine._idle_motion_level == "reduced"
    assert engine._micro_remaining >= 8.0
    assert engine._vrm_smoothing_rate < 15.0


def test_low_power_idle_can_stop_micro_gestures_and_preserve_blink_pipeline():
    engine = LunaAvatarBehaviorEngine()
    engine.set_performance_budget(idle_motion="off", viseme_smoothing_ms=30)

    assert engine._idle_motion_level == "off"
    assert engine._micro_kind == ""
    assert engine._micro_remaining == 9999.0
    assert engine._vrm_smoothing_rate == 24.0


def test_low_power_profile_keeps_blink_and_breath_alive_while_micro_motion_is_off():
    engine = LunaAvatarBehaviorEngine(seed=15)
    engine.set_performance_budget(idle_motion="off", viseme_smoothing_ms=45)
    engine._blink_remaining = 0.05
    # Fix the phase so the test always covers a complete breathing cycle.
    engine._breath_period = 4.0
    engine._breath_target_period = 4.0
    engine._breath_phase = 0.0
    engine._time = 0.0

    frames = [engine.step(0.05) for _ in range(81)]

    assert max(frame.arkit_blendshapes["eyeBlinkLeft"] for frame in frames) > 0.8
    breath_values = [frame.body_motion["breath"] for frame in frames]
    assert min(breath_values) < 0.5 < max(breath_values)
    assert all(frame.enabled for frame in frames)


def test_unknown_idle_level_falls_back_to_full_motion():
    engine = LunaAvatarBehaviorEngine()
    engine.set_performance_budget(idle_motion="unexpected", viseme_smoothing_ms=200)

    assert engine._idle_motion_level == "full"
    assert engine._vrm_smoothing_rate == 4.0
