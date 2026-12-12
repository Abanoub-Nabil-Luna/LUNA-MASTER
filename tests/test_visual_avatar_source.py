"""Source-level checks for the VisualAvatar feature (Qt runtime is optional)."""
from pathlib import Path


def test_avatar_module_has_all_runtime_states():
    source = (Path(__file__).resolve().parents[1] / "modules" / "core" / "core_vision" / "lok_visual_avatar.py").read_text(encoding="utf-8")
    for state in ("ready", "listening", "thinking", "speaking", "error", "offline"):
        assert f'"{state}"' in source


def test_avatar_uses_no_external_assets_or_network():
    source = (Path(__file__).resolve().parents[1] / "modules" / "core" / "core_vision" / "lok_visual_avatar.py").read_text(encoding="utf-8").lower()
    assert "http://" not in source and "https://" not in source
    assert "load(" not in source
    assert "qtimer" in source and "qpainter" in source



def test_qt_fallback_uses_existing_speech_emphasis_gestures_without_double_driving_3d():
    source = (
        Path(__file__).resolve().parents[1]
        / "modules"
        / "core"
        / "core_vision"
        / "lok_visual_avatar.py"
    ).read_text(encoding="utf-8")
    assert "def _drive_qt_speech_emphasis(" in source
    assert "if not self._external_rendering:" in source
    assert 'gesture = "soft_emphasis" if energy >= 0.62 else "nod"' in source
    assert "self._last_speech_emphasis_gesture_at" in source
    assert "cooldown = 2.35 / max(0.8, min(1.3, pace))" in source

def test_qt_fallback_uses_shared_asymmetric_breathing_and_state_aware_blinks():
    source = (
        Path(__file__).resolve().parents[1]
        / "modules"
        / "core"
        / "core_vision"
        / "lok_visual_avatar.py"
    ).read_text(encoding="utf-8")
    behavior = (
        Path(__file__).resolve().parents[1]
        / "modules"
        / "core"
        / "ui_support"
        / "luna_avatar_behavior.py"
    ).read_text(encoding="utf-8")
    assert "from luna_avatar_behavior import AvatarFrame, LunaAvatarBehaviorEngine, respiration_envelope" in source
    assert "breath_phase = (t / self._breath_period + self._breath_phase) % 1.0" in source
    assert "self._breath_target_period = self._next_breath_period()" in source
    assert "def _next_blink_interval(self)" in source
    assert 'if self._state == "offline":' in source
    assert "if self._enabled and state == \"error\":" in source
    assert "elif self._enabled and state == \"listening\":" in source
    assert "def respiration_envelope(phase: float) -> float:" in behavior
    assert "_respiration_envelope = respiration_envelope" in behavior
