from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

import pytest  # noqa: E402

from luna_avatar_performance import (  # noqa: E402
    EFFECTS_LEVELS,
    IDLE_MOTION_LEVELS,
    PROFILE_NAMES,
    AvatarPerformanceProfile,
    build_profile,
    resolve_profile,
    suggest_profile,
)


def test_profile_names_are_exactly_low_balanced_high():
    assert PROFILE_NAMES == ("low", "balanced", "high")


def test_profiles_escalate_budgets_monotonically():
    low = build_profile("low")
    balanced = build_profile("balanced")
    high = build_profile("high")
    assert low.renderer_fps_cap < balanced.renderer_fps_cap < high.renderer_fps_cap
    assert low.max_concurrent_gestures < high.max_concurrent_gestures
    assert low.effects_level < balanced.effects_level < high.effects_level
    assert low.behavior_tick_ms > balanced.behavior_tick_ms > high.behavior_tick_ms


def test_all_profiles_use_defined_levels_only():
    for name in PROFILE_NAMES:
        profile = build_profile(name)
        assert profile.effects_level in EFFECTS_LEVELS
        assert profile.idle_motion in IDLE_MOTION_LEVELS
        assert profile.renderer_fps_cap > 0
        assert profile.viseme_smoothing_ms > 0


def test_build_profile_rejects_unknown_modes():
    with pytest.raises(KeyError):
        build_profile("turbo")


def test_profiles_are_immutable():
    profile = build_profile("low")
    with pytest.raises(Exception):
        profile.renderer_fps_cap = 120  # type: ignore[misc]


def test_suggest_profile_scales_with_ram_and_defaults_to_balanced():
    assert suggest_profile(None).name == "balanced"
    assert suggest_profile(0).name == "balanced"
    assert suggest_profile("bad-input").name == "balanced"  # type: ignore[arg-type]
    assert suggest_profile(4).name == "low"
    assert suggest_profile(8).name == "balanced"
    assert suggest_profile(32).name == "high"


def test_resolve_profile_explicit_mode_wins_and_records_source():
    explicit = resolve_profile("low", total_ram_gb=64)
    assert explicit.name == "low"
    assert explicit.source == "explicit"
    auto = resolve_profile(None, total_ram_gb=4)
    assert auto.name == "low"
    assert auto.source == "auto"


def test_overrides_contract_is_flat_and_consumable():
    overrides = build_profile("low").as_overrides()
    assert "name" not in overrides
    assert set(overrides) == {
        "renderer_fps_cap",
        "behavior_tick_ms",
        "max_concurrent_gestures",
        "effects_level",
        "idle_motion",
        "viseme_smoothing_ms",
        "source",
    }


def test_frame_budget_module_caps_real_render_loop():
    src = ROOT / "modules" / "avatar3d" / "src" / "frame-budget.js"
    assert src.exists(), "frame-budget.js must exist next to the TalkingHead page source"
    text = src.read_text(encoding="utf-8")
    assert "export function createFrameBudget" in text
    assert "const MIN_FPS = 10;" in text
    assert "const MAX_FPS = 60;" in text
    assert "head.animFrameDur = 1000 / fps;" in text
    assert 'typeof head.start === "function"' in text
    assert 'typeof head.stop === "function"' in text


def test_talkinghead_page_owns_the_render_loop_budget():
    main = (ROOT / "modules" / "avatar3d" / "src" / "main.js").read_text(encoding="utf-8")
    assert 'createFrameBudget' in main
    assert 'from "./frame-budget.js"' in main
    assert "frameBudget.attach(head);" in main
    assert "frameBudget.apply();" in main
    assert "frameBudget.detach();" in main
    assert 'document.addEventListener("visibilitychange"' in main
    assert "frameBudget.setHidden(document.hidden);" in main
    assert "setFrameBudget" in main


def test_display_and_host_forward_the_budget_to_the_3d_page():
    display = (CORE / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")
    host = (CORE / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
    assert "self._talkinghead.set_frame_budget_fps(fps)" in display
    assert "def set_frame_budget_fps(" in host
    assert "def set_frame_budget_paused(" in host
    assert "window.VEIOAvatar.setFrameBudget(" in host
    assert "self.set_frame_budget_paused(True)" in host
    assert "self.set_frame_budget_paused(False)" in host
