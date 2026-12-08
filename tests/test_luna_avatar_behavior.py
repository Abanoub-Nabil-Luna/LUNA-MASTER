"""Behavior-level tests for LUNA's renderer-independent avatar engine."""
import json
import math

from luna_avatar_behavior import (\n    LunaAvatarBehaviorEngine,\n    build_approximate_viseme_timeline,\n    build_viseme_timeline,\n)


def test_frame_exposes_vrm_arkit_gaze_and_body_contracts():
    engine = LunaAvatarBehaviorEngine(seed=4)
    frame = engine.step(1 / 60)
    payload = frame.to_dict()

    assert "happy" in payload["vrm_expressions"]
    assert "blink" in payload["vrm_expressions"]
    assert "jawOpen" in payload["arkit_blendshapes"]
    assert set(payload["look_at"]) == {"x", "y"}
    assert set(payload["head_rotation"]) == {"yaw", "pitch", "roll"}
    assert set(payload["body_motion"]) == {"breath", "lean", "shoulder_sway"}
    json.dumps(payload, ensure_ascii=False)


def test_emotion_alias_and_low_confidence_handling():
    engine = LunaAvatarBehaviorEngine(seed=2)
    assert engine.set_emotion("excited", intensity=0.8, confidence=0.9)
    assert engine.emotion == "happy"
    before = engine.step(0.05).vrm_expressions["happy"]

    assert not engine.set_emotion("sad", intensity=1.0, confidence=0.1)
    assert engine.emotion == "happy"
    after = engine.step(0.05).vrm_expressions["happy"]
    assert after >= before


def test_emotion_blends_smoothly_and_fades_after_its_hold_time():
    engine = LunaAvatarBehaviorEngine(seed=3)
    engine.set_emotion("sad", intensity=1.0, confidence=1.0, duration=0.1)
    values = []
    for _ in range(120):
        values.append(engine.step(0.05).vrm_expressions["sad"])
    assert max(values) > 0.15
    assert values[-1] < max(values)
    assert engine.emotion == "neutral"


def test_attention_target_is_clamped_and_gaze_moves_gradually():
    engine = LunaAvatarBehaviorEngine(seed=7)
    engine.set_attention_target(4.0, -4.0)
    first = engine.step(0.02)
    last = first
    for _ in range(40):
        last = engine.step(0.02)

    assert -1.0 <= last.look_at["x"] <= 1.0
    assert -1.0 <= last.look_at["y"] <= 1.0
    assert last.look_at["x"] > 0.8
    assert last.look_at["y"] < -0.8
    assert abs(first.look_at["x"]) < abs(last.look_at["x"])


def test_reactions_are_named_interruptible_and_return_to_idle():
    engine = LunaAvatarBehaviorEngine(seed=10)
    assert engine.trigger_reaction("greeting")
    assert not engine.trigger_reaction("unknown-reaction")
    first = engine.step(0.04)
    assert first.reaction == "greeting"

    assert engine.trigger_reaction("curious")
    switched = engine.step(0.04)
    assert switched.reaction == "curious"

    for _ in range(100):
        frame = engine.step(0.05)
    assert frame.reaction == ""


def test_viseme_stream_takes_precedence_over_audio_rms_fallback():
    engine = LunaAvatarBehaviorEngine(seed=5)
    engine.set_audio_level(0.8)
    engine.set_viseme("ee", 0.7)
    frame = engine.step(0.05)
    assert frame.vrm_expressions["ee"] > 0.0
    assert frame.arkit_blendshapes["viseme_ee"] > 0.0
    assert frame.speech_level == 0.8

    engine.set_viseme(None, 0.0)
    fallback = engine.step(0.05)
    assert fallback.vrm_expressions["aa"] > 0.0
    assert fallback.arkit_blendshapes["jawOpen"] > 0.0


def test_blink_is_irregular_and_automatic():
    engine = LunaAvatarBehaviorEngine(seed=12)
    samples = []
    for _ in range(180):
        samples.append(engine.step(0.05).vrm_expressions["blink"])
    assert max(samples) > 0.8
    assert sum(value > 0.8 for value in samples) < 20


def test_offline_state_clears_attention_reactions_and_visemes():
    engine = LunaAvatarBehaviorEngine(seed=11)
    engine.set_attention_target(1.0, 1.0)
    engine.set_viseme("aa", 1.0)
    engine.trigger_reaction("surprised")
    engine.set_state("offline")
    frame = engine.step(0.05)

    assert frame.state == "offline"
    assert frame.reaction == ""
    assert frame.speech_level == 0.0
    assert frame.look_at["x"] == 0.0
    assert frame.look_at["y"] == 0.0


def test_all_renderer_values_remain_finite_and_normalized():
    engine = LunaAvatarBehaviorEngine(seed=1)
    engine.set_emotion("surprised", 1.0, 1.0)
    engine.trigger_reaction("amused")
    engine.set_attention_target(-0.5, 0.25)
    engine.set_viseme("ou", 1.0)

    for _ in range(160):
        frame = engine.step(0.025)
        for group in (frame.vrm_expressions, frame.custom_expressions, frame.arkit_blendshapes):
            assert all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in group.values())
        assert all(math.isfinite(value) for value in frame.head_rotation.values())
        assert all(-1.0 <= value <= 1.0 for value in frame.look_at.values())


def test_reduced_motion_returns_a_neutral_safe_frame():
    engine = LunaAvatarBehaviorEngine(seed=6)
    engine.set_emotion("happy", 1.0, 1.0)
    engine.set_enabled(False)
    frame = engine.step(0.05)

    assert frame.emotion == "neutral"
    assert frame.speech_level == 0.0
    assert not any(frame.vrm_expressions.values())



def test_existing_qt_avatar_is_wired_to_behavior_engine():
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[1]
        / "modules"
        / "core"
        / "lok_visual_avatar.py"
    ).read_text(encoding="utf-8")
    assert "LunaAvatarBehaviorEngine()" in source
    assert "self._behavior_frame = self._behavior.step(dt)" in source
    assert "def observe_user_text" in source
    assert "def set_viseme" in source
    assert "def set_attention_target" in source
    assert "def behavior_frame" in source


def test_manual_attention_target_is_not_overwritten_by_cursor_tracking():
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[1]
        / "modules"
        / "core"
        / "lok_visual_avatar.py"
    ).read_text(encoding="utf-8")
    assert "self._manual_attention = x is not None" in source
    assert "and not self._manual_attention" in source



def test_tts_word_boundaries_become_sorted_viseme_events_in_milliseconds():
    timeline = build_viseme_timeline([
        {"offset": 0, "duration": 5_000_000, "text": "Hello"},
        {"offset": 5_500_000, "duration": 4_000_000, "text": "لونا"},
    ])
    assert timeline
    assert timeline == sorted(timeline, key=lambda item: item["start_ms"])
    assert timeline[0]["start_ms"] >= 0
    assert timeline[-1]["end_ms"] <= 950
    assert {item["viseme"] for item in timeline} <= {"aa", "ih", "ee", "oh", "ou"}
    assert any(item["text"] == "لونا" and item["viseme"] == "ou" for item in timeline)


def test_local_tts_without_timing_gets_duration_based_fallback():
    timeline = build_approximate_viseme_timeline("Hello يا لونا", 1800)
    assert timeline
    assert timeline[0]["start_ms"] >= 0
    assert timeline[-1]["end_ms"] <= 1800
    assert all(item["end_ms"] > item["start_ms"] for item in timeline)
    assert build_approximate_viseme_timeline("", 1000) == []
