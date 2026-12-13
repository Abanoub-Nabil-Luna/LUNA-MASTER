"""Behavior-level tests for LUNA's renderer-independent avatar engine."""
import json
import math

from luna_avatar_behavior import (
    LunaAvatarBehaviorEngine,
    _respiration_envelope,
    respiration_envelope,
    build_approximate_viseme_timeline,
    build_approximate_speech_prosody_timeline,
    build_speech_prosody_timeline,
    speech_prosody_at,
    build_viseme_timeline,
    build_viseme_timeline_from_arrays,
)


def test_frame_exposes_vrm_arkit_gaze_and_body_contracts():
    engine = LunaAvatarBehaviorEngine(seed=4)
    frame = engine.step(1 / 60)
    payload = frame.to_dict()

    assert "happy" in payload["vrm_expressions"]
    assert "blink" in payload["vrm_expressions"]
    assert "jawOpen" in payload["arkit_blendshapes"]
    assert set(payload["look_at"]) == {"x", "y"}
    assert set(payload["head_rotation"]) == {"yaw", "pitch", "roll"}
    assert {"breath", "lean", "shoulder_sway"} <= set(payload["body_motion"])
    assert {"arm_lift_left", "arm_lift_right", "elbow_bend_left", "elbow_bend_right"} <= set(payload["body_motion"])
    assert payload["enabled"] is True
    json.dumps(payload, ensure_ascii=False)


def test_emotion_alias_and_low_confidence_handling():
    engine = LunaAvatarBehaviorEngine(seed=2)
    assert engine.set_emotion("excited", intensity=0.8, confidence=0.9)
    assert engine.emotion == "excited"
    before = engine.step(0.05).facs_action_units["AU12"]

    assert not engine.set_emotion("sad", intensity=1.0, confidence=0.1)
    assert engine.emotion == "excited"
    after = engine.step(0.05).facs_action_units["AU12"]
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


def test_public_respiration_curve_matches_private_engine_alias():
    assert respiration_envelope is _respiration_envelope
    assert respiration_envelope(0.34) == 1.0
    assert respiration_envelope(0.40) == 1.0
    assert respiration_envelope(0.90) == 0.0


def test_breathing_curve_has_a_shorter_inhale_and_longer_smooth_exhale():
    samples = [_respiration_envelope(index / 100.0) for index in range(101)]

    assert samples[0] == 0.0
    assert samples[34] == 1.0
    assert samples[37] == 1.0
    assert samples[40] == 1.0
    assert samples[65] == 0.5
    assert samples[90] == 0.0
    assert samples[-1] == 0.0
    assert all(left <= right for left, right in zip(samples[:35], samples[1:35]))
    assert all(left >= right for left, right in zip(samples[40:91], samples[41:92]))


def test_blink_cycle_resets_on_offline_and_resumes_with_a_fresh_delay():
    engine = LunaAvatarBehaviorEngine(seed=13)
    engine._blink_elapsed = 0.06
    engine._blink_weight = 0.9
    engine._double_blink_pending = True

    engine.set_state("offline")
    assert engine._blink_elapsed is None
    assert engine._blink_weight == 0.0
    assert engine._double_blink_pending is False
    offline = engine.step(0.05)
    assert offline.enabled is True
    assert offline.arkit_blendshapes["eyeBlinkLeft"] == 0.0
    assert offline.arkit_blendshapes["eyeBlinkRight"] == 0.0

    engine.set_state("ready")
    assert 0.65 <= engine._blink_remaining <= 1.35
    samples = [engine.step(0.05).arkit_blendshapes["eyeBlinkLeft"] for _ in range(36)]
    assert max(samples) > 0.8


def test_disabled_frame_tells_renderers_to_release_all_motion_channels():
    engine = LunaAvatarBehaviorEngine(seed=14)
    engine.set_enabled(False)
    disabled = engine.step(0.05)
    assert disabled.enabled is False
    assert disabled.body_motion["breath"] == 0.0

    engine.set_enabled(True)
    resumed = engine.step(0.05)
    assert resumed.enabled is True
    assert 0.55 <= engine._blink_remaining <= 1.35


def test_talkinghead_uses_one_owner_for_natural_blink_gaze_and_breathing():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    main = (root / "modules" / "avatar3d" / "src" / "main.js").read_text(encoding="utf-8")
    owner = (
        root / "modules" / "avatar3d" / "src" / "natural-motion-ownership.js"
    ).read_text(encoding="utf-8")

    assert "configureLunaNaturalMotionOwnership(head)" in main
    assert "avatarIdleEyeContact: 0" in main
    assert "avatarSpeakingEyeContact: 0" in main
    assert "head.makeEyeContact(" not in main
    assert '"breathing"' in owner
    assert '"head"' in owner
    assert '"eyes"' in owner
    assert '"blink"' in owner
    assert "headMotionBlocked: screenFocusActive" in main
    assert "motion.face.reset()" in main
    assert "clearLunaScreenFocus(head)" in main
    assert "screenFocusUntil = 0" in main
    assert "blockHead: screenFocusActive" in main
    assert 'motion?.body?.stop("head")' in main
    assert 'head: { choice: "screen_focus" }' in main
    assert "headMotionBlocked," in main
    assert "applyBehaviorEyeFrame(head, frame, activeBehaviorEyeMorphs)" in main


def test_screen_focus_lock_covers_talkinghead_ramp_and_requested_hold():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    main = (root / "modules" / "avatar3d" / "src" / "main.js").read_text(encoding="utf-8")

    assert "getLunaScreenFocusLockDurationMs(ms)" in main
    assert "return 750 + hold;" in (
        root / "modules" / "avatar3d" / "src" / "natural-motion-ownership.js"
    ).read_text(encoding="utf-8")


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
        / "core_vision"
        / "lok_visual_avatar.py"
    ).read_text(encoding="utf-8")
    assert "LunaAvatarBehaviorEngine()" in source
    assert "self._behavior_frame = self._behavior.step(behavior_dt)" in source
    assert "def observe_user_text" in source
    assert "def set_viseme" in source
    assert "def set_attention_target" in source
    assert "def behavior_frame" in source
    assert "def set_speech_prosody(" in source
    assert "behavior_started = self._behavior.set_gesture(name)" in source
    assert "if not behavior_started:" in source
    assert '"hand_on_heart": (1.35' in source


def test_manual_attention_target_is_not_overwritten_by_cursor_tracking():
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[1]
        / "modules"
        / "core"
        / "core_vision"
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
    assert {item["viseme"] for item in timeline} <= {
        "aa", "ih", "ee", "oh", "ou", "PP", "FF", "TH", "DD",
        "KK", "CH", "SS", "NN", "RR", "SIL",
    }
    assert any(item["text"] == "لونا" and item["viseme"] == "ou" for item in timeline)
    assert any(item["viseme"] == "NN" for item in timeline)
    assert all(item["end_ms"] > item["start_ms"] for item in timeline)


def test_local_tts_without_timing_gets_duration_based_fallback():
    timeline = build_approximate_viseme_timeline("Hello يا لونا", 1800)
    assert timeline
    assert timeline[0]["start_ms"] >= 0
    assert timeline[-1]["end_ms"] <= 1800
    assert all(item["end_ms"] > item["start_ms"] for item in timeline)
    assert build_approximate_viseme_timeline("", 1000) == []


def test_taa_marbuta_ends_the_word_with_an_open_mouth_shape():
    timeline = build_viseme_timeline([{"offset": 0, "duration": 6_000_000, "text": "مدرسة"}])
    assert timeline
    assert timeline[-1]["viseme"] == "aa"
    assert any(item["viseme"] == "DD" for item in timeline[:-1])


def test_sun_letter_after_definite_article_is_geminated_without_a_lam_event():
    timeline = build_viseme_timeline([{"offset": 0, "duration": 6_000_000, "text": "الشمس"}])
    visemes = [item["viseme"] for item in timeline]
    assert visemes[0] == "aa"
    assert "DD" not in visemes
    assert visemes[1] == "CH"
    assert visemes[-1] == "SS"


def test_moon_letter_after_definite_article_keeps_the_lam_event():
    timeline = build_viseme_timeline([{"offset": 0, "duration": 6_000_000, "text": "القمر"}])
    visemes = [item["viseme"] for item in timeline]
    assert visemes[0] == "aa"
    assert "DD" in visemes
    assert "KK" in visemes


def test_sun_letter_assimilation_applies_after_common_prefixes():
    timeline = build_viseme_timeline([{"offset": 0, "duration": 6_000_000, "text": "بالسلامة"}])
    visemes = [item["viseme"] for item in timeline]
    assert visemes[0] == "PP"
    assert visemes[1] == "aa"
    assert "DD" not in visemes[:3]
    assert visemes[2] == "SS"



def test_facs_catalog_drives_composed_expression_units_and_arkit_shapes():
    engine = LunaAvatarBehaviorEngine(seed=20)
    assert engine.set_emotion("happy", intensity=0.8, confidence=1.0, duration=1.0)
    frame = engine.step(0.05)

    assert frame.facs_action_units
    assert frame.facs_action_units["AU12"] > 0.0
    assert frame.arkit_blendshapes["mouthSmileLeft"] > 0.0
    assert frame.arkit_blendshapes["mouthSmileRight"] > 0.0
    # A smile is composed with the eye/lid action units, not only mouth corners.
    assert frame.arkit_blendshapes["eyeSquintLeft"] > 0.0


def test_surprise_beat_keeps_compact_fallback_mood_available():
    engine = LunaAvatarBehaviorEngine(seed=21)
    assert engine.set_emotion("surprised", intensity=0.7, confidence=1.0, duration=0.8)
    frame = engine.step(0.05)
    assert frame.vrm_expressions["surprised"] > 0.0


def test_oculus_visemes_are_preserved_for_full_viseme_rigs():
    engine = LunaAvatarBehaviorEngine(seed=22)
    engine.set_viseme("PP", 0.82)
    frame = engine.step(0.03)

    assert frame.oculus_visemes == {"PP": frame.speech_level}
    assert frame.arkit_blendshapes["viseme_PP"] > 0.0
    # Bilabial consonants must not be turned into an open AA/jaw mouth.
    assert frame.arkit_blendshapes.get("jawOpen", 0.0) == 0.0
    assert frame.vrm_expressions["aa"] == 0.0


def test_timestamped_oculus_viseme_arrays_keep_exact_labels_and_timing():
    timeline = build_viseme_timeline_from_arrays(
        ["PP", "AA", "E", "U", "BAD"],
        [0, 105, 220, 340, 480],
        [90, 100, 95, 120, 80],
    )
    assert [item["viseme"] for item in timeline] == ["PP", "AA", "E", "U"]
    assert timeline[0] == {"start_ms": 0.0, "end_ms": 90.0, "viseme": "PP"}
    assert timeline[2]["start_ms"] == 220.0
    assert timeline[-1]["end_ms"] == 460.0



def test_facs_catalog_is_loaded_from_the_vendored_motion_engine_for_windows_builds():
    from pathlib import Path

    project_root = Path(__file__).resolve().parents[1]
    catalog = project_root / "modules" / "avatar3d" / "vendor" / "motion-engine" / "src" / "facs.json"
    spec = (project_root / "VEIO.spec").read_text(encoding="utf-8")
    behavior = (project_root / "modules" / "core" / "ui_support" / "luna_avatar_behavior.py").read_text(encoding="utf-8")
    assert catalog.is_file()
    assert '"expressions"' in catalog.read_text(encoding="utf-8")
    assert "avatar3d_datas" in spec
    assert "AVATAR3D_DIST.rglob" in spec
    assert "relative_catalog" in behavior
    assert '"luna_avatar_behavior"' in spec
    assert '"luna_avatar_director"' in spec
    extras = project_root / "modules" / "avatar3d" / "src" / "luna-facs-extras.json"
    assert extras.is_file()
    assert '"embarrassed"' in extras.read_text(encoding="utf-8")
    assert "LUNA_FACS_EXTRAS" in spec
    assert "avatar_facs_extras_datas" in spec
    assert "*avatar_facs_extras_datas" in spec



def test_upper_body_gestures_emit_rig_channels_and_fade_out():
    engine = LunaAvatarBehaviorEngine(seed=45)
    assert engine.set_gesture("wave", intensity=0.85)
    first = engine.step(0.05)

    assert first.gesture == "wave"
    assert first.body_motion["arm_lift_right"] > 0.0
    assert first.body_motion["elbow_bend_right"] > 0.0

    for _ in range(45):
        last = engine.step(0.05)
    assert last.gesture == ""
    assert last.body_motion["arm_lift_right"] == 0.0
    assert last.body_motion["hand_wave_right"] == 0.0


def test_head_gestures_are_part_of_the_renderer_neutral_frame():
    engine = LunaAvatarBehaviorEngine(seed=46)
    assert engine.set_gesture("nod")
    frame = engine.step(0.05)

    assert frame.gesture == "nod"
    assert frame.body_motion["gesture_head_pitch"] > 0.0
    assert frame.head_rotation["pitch"] > 0.0



def test_identical_reactions_and_gestures_obey_cooldowns():
    engine = LunaAvatarBehaviorEngine(seed=101)
    assert engine.trigger_reaction("greeting")
    assert not engine.trigger_reaction("greeting")
    assert engine.set_gesture("wave")
    assert not engine.set_gesture("wave")
    assert not engine.set_gesture("nod")  # Do not interrupt a different active gesture.
    assert engine.set_gesture("nod", force=True)

    # Cooldowns age with simulated time and permit the same action again later.
    for _ in range(80):
        engine.step(0.05)
    assert engine.trigger_reaction("greeting")
    assert engine.set_gesture("wave")


def test_conversation_gaze_stays_near_the_camera_between_natural_saccades():
    for state in ("listening", "speaking"):
        engine = LunaAvatarBehaviorEngine(seed=202)
        engine.set_state(state)
        for _ in range(240):
            frame = engine.step(0.025)
        assert abs(frame.look_at["x"]) <= 0.18
        assert abs(frame.look_at["y"]) <= 0.10


def test_arabic_word_timeline_includes_consonant_viseme_classes_and_short_vowels():
    timeline = build_viseme_timeline([
        {"offset": 1_000_000, "duration": 5_000_000, "text": "بَفثتْكجشسرن"},
    ])
    labels = {event["viseme"] for event in timeline}
    assert {"PP", "FF", "TH", "DD", "KK", "CH", "SS", "RR", "NN", "aa"} <= labels
    assert min(event["start_ms"] for event in timeline) >= 100.0
    assert max(event["end_ms"] for event in timeline) <= 600.0
    assert timeline == sorted(timeline, key=lambda event: event["start_ms"])
    assert all(left["end_ms"] <= right["start_ms"] for left, right in zip(timeline, timeline[1:]))


def test_arabic_shadda_lengthens_a_repeated_consonant_pose():
    single = build_viseme_timeline([{"offset": 0, "duration": 2_000_000, "text": "بف"}])
    doubled = build_viseme_timeline([{"offset": 0, "duration": 2_000_000, "text": "بّف"}])
    single_pp = next(event for event in single if event["viseme"] == "PP")
    doubled_pp = next(event for event in doubled if event["viseme"] == "PP")
    assert doubled_pp["end_ms"] - doubled_pp["start_ms"] > single_pp["end_ms"] - single_pp["start_ms"]


def test_sentence_boundary_fallback_splits_coarse_timing_across_words():
    timeline = build_viseme_timeline([
        {"offset": 1_000_000, "duration": 6_000_000, "text": "بَس لونا"}
    ])
    assert {event["text"] for event in timeline} == {"بَس", "لونا"}
    assert min(event["start_ms"] for event in timeline) >= 100.0
    assert max(event["end_ms"] for event in timeline) <= 700.0
    assert timeline == sorted(timeline, key=lambda event: event["start_ms"])
    assert all(left["end_ms"] <= right["start_ms"] for left, right in zip(timeline, timeline[1:]))


def test_local_tts_produces_approximate_viseme_timeline_for_avatar_lipsync():
    from pathlib import Path
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
    from main_source import main_source
    # تشغيل TTS ولipsync في modules/services/voice_runtime.py منذ دفعة D1.
    main = main_source()

    WORKERS_SRC = (Path(__file__).resolve().parents[1] / 'modules' / 'workers' / 'background.py').read_text(encoding='utf-8')
    assert "build_approximate_viseme_timeline(current_tts_text, duration_ms)" in main
    assert "from loky_speech import synthesize_voicetut" in WORKERS_SRC



def test_tts_prosody_timeline_preserves_provider_word_timing_and_punctuation():
    timeline = build_speech_prosody_timeline([
        {"offset": 0, "duration": 4_000_000, "text": "بالضبط،"},
        {"offset": 4_600_000, "duration": 5_000_000, "text": "ده مهم!"},
    ])
    assert len(timeline) == 2
    assert timeline[0]["start_ms"] == 0.0
    assert timeline[1]["start_ms"] == 460.0
    assert timeline[0]["pause"] >= 0.38
    assert timeline[1]["emphasis"] >= 0.46
    assert all(0.65 <= item["pace"] <= 1.5 for item in timeline)
    assert all(0.0 <= item["energy"] <= 1.0 for item in timeline)


def test_local_tts_prosody_fallback_stays_inside_audio_duration():
    timeline = build_approximate_speech_prosody_timeline("كلام سريع، وبعده تأكيد مهم!", 1400)
    assert timeline
    assert timeline[0]["start_ms"] == 0.0
    assert timeline[-1]["end_ms"] <= 1400.1
    assert any(item["emphasis"] >= 0.46 for item in timeline)
    assert any(item["pause"] >= 0.38 for item in timeline)


def test_speech_prosody_reaches_body_frame_and_resets_outside_speaking():
    engine = LunaAvatarBehaviorEngine(seed=66)
    assert engine.set_state("speaking")
    engine.set_speech_prosody(pace=1.32, energy=0.91, emphasis=0.84, pause=0.42)
    speaking = engine.step(0.03)
    assert speaking.body_motion["speech_pace"] == 1.32
    assert speaking.body_motion["speech_energy"] == 0.91
    assert speaking.body_motion["speech_emphasis"] == 0.84
    assert speaking.body_motion["speech_pause"] == 0.42

    assert engine.set_state("ready")
    resting = engine.step(0.03)
    assert resting.body_motion["speech_pace"] == 1.0
    assert resting.body_motion["speech_energy"] == 0.0
    assert resting.body_motion["speech_emphasis"] == 0.0
    assert resting.body_motion["speech_pause"] == 0.0


def test_qt_fallback_renders_asymmetric_mouth_and_timed_speech_cues():
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[1]
        / "modules"
        / "core"
        / "core_vision"
        / "lok_visual_avatar.py"
    ).read_text(encoding="utf-8")
    assert "mouth_asymmetry: float = 0.0" in source
    assert "pose.mouth_asymmetry = _clamp(" in source
    assert "face.get(\"browOuterUpRight\", 0.0)" in source
    assert "speech_emphasis = _clamp(body.get(\"speech_emphasis\"" in source



def test_shared_behavior_engine_accepts_all_stage1_conversational_gestures():
    cases = {
        "explain": ("arm_lift_left", "arm_lift_right"),
        "present": ("arm_lift_right",),
        "soft_emphasis": ("arm_lift_right",),
    }
    for gesture, channels in cases.items():
        engine = LunaAvatarBehaviorEngine(seed=77)
        assert engine.set_gesture(gesture)
        frame = engine.step(0.04)
        assert frame.gesture == gesture
        assert all(frame.body_motion[channel] > 0.0 for channel in channels)



def test_custom_asymmetric_facs_moods_drive_the_qt_expression_frame():
    for expression, left_shape, right_shape in (
        ("smirk_left", "mouthSmileLeft", "mouthSmileRight"),
        ("smirk_right", "mouthSmileRight", "mouthSmileLeft"),
        ("embarrassed", "mouthSmileLeft", "mouthSmileRight"),
        ("uncertain", "browOuterUpRight", "browOuterUpLeft"),
    ):
        engine = LunaAvatarBehaviorEngine(seed=303)
        assert engine.set_emotion(expression, intensity=0.8, confidence=1.0)
        frame = engine.step(0.04)
        assert frame.facs_action_units
        assert frame.arkit_blendshapes[left_shape] > frame.arkit_blendshapes[right_shape]



def test_tts_prosody_applies_punctuation_pause_between_words_not_during_them():
    timeline = build_speech_prosody_timeline([
        {"offset": 0, "duration": 1_000_000, "text": "بالضبط،"},
        {"offset": 1_300_000, "duration": 1_200_000, "text": "ده"},
        {"offset": 2_900_000, "duration": 1_500_000, "text": "مهم!"},
    ])

    during_first_word = speech_prosody_at(50, timeline)
    after_comma = speech_prosody_at(115, timeline)
    during_second_word = speech_prosody_at(160, timeline)
    after_final_word = speech_prosody_at(450, timeline)

    assert during_first_word[3] == 0.08
    assert after_comma[3] >= 0.38
    assert during_second_word[3] == 0.08
    assert after_final_word[3] >= 0.78


def test_approximate_tts_prosody_reserves_time_for_estimated_punctuation_gaps():
    timeline = build_approximate_speech_prosody_timeline("كلام سريع، وبعده تأكيد مهم!", 1400)
    assert timeline
    assert timeline[-1]["end_ms"] <= 1400.1
    assert any(
        timeline[index]["end_ms"] < timeline[index + 1]["start_ms"]
        for index in range(len(timeline) - 1)
    )
    assert speech_prosody_at(1390, timeline)[3] >= 0.46


def test_main_audio_clock_routes_timed_prosody_to_the_shared_avatar_controller():
    from pathlib import Path
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
    from main_source import main_source
    main = main_source()
    assert "speech_prosody_at," in main
    assert "pace, energy, emphasis, pause = speech_prosody_at(" in main
    assert "ev_avatar.set_speech_prosody(pace, energy, emphasis, pause)" in main
    host = (
        Path(__file__).resolve().parents[1]
        / "modules"
        / "core"
        / "ui_support"
        / "luna_avatar_host.py"
    ).read_text(encoding="utf-8")
    assert '"frame": self._controller.behavior_frame' in host
