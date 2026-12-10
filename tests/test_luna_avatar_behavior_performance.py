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


def test_unknown_idle_level_falls_back_to_full_motion():
    engine = LunaAvatarBehaviorEngine()
    engine.set_performance_budget(idle_motion="unexpected", viseme_smoothing_ms=200)

    assert engine._idle_motion_level == "full"
    assert engine._vrm_smoothing_rate == 4.0
