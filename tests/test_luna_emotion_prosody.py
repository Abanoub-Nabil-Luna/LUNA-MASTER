# -*- coding: utf-8 -*-
"""اختبارات جسر النبرة العاطفية (المرحلة 5 — ربط المشاعر بالنبرة).

تغطي: اكتمال الخريطة، الحصر في مدى محرك السلوك وTTS، تمييع الثقة نحو
الحيادي، الأمان مع مدخلات غير معروفة، والربط الفعلي مع محرك السلوك.
"""

from __future__ import annotations

import pytest

from luna_emotion_prosody import (
    EMOTION_PROSODY,
    PACE_RANGE,
    TTS_SPEED_RANGE,
    apply_emotion_prosody,
    prosody_for_emotion,
)


class ProsodyRecorder:
    def __init__(self):
        self.calls = []

    def set_speech_prosody(self, pace=1.0, energy=0.0, emphasis=0.0, pause=0.0):
        self.calls.append({"pace": pace, "energy": energy, "emphasis": emphasis, "pause": pause})


class TestProsodyMapping:
    @pytest.mark.parametrize(
        "emotion",
        ["happy", "excited", "sad", "angry", "anxious", "tired", "curious", "focused", "mixed", "neutral"],
    )
    def test_every_emotion_has_prosody(self, emotion):
        prosody = prosody_for_emotion(emotion, 1.0)
        assert prosody["emotion"] == emotion
        assert set(prosody) == {
            "pace",
            "energy",
            "emphasis",
            "pause",
            "tts_speed",
            "cinematic_style",
            "emotion",
        }

    @pytest.mark.parametrize(
        "emotion",
        ["happy", "excited", "sad", "angry", "anxious", "tired", "curious", "focused", "mixed", "neutral"],
    )
    def test_values_stay_inside_behavior_engine_ranges(self, emotion):
        prosody = prosody_for_emotion(emotion, 1.0)
        low, high = PACE_RANGE
        assert low <= prosody["pace"] <= high
        for key in ("energy", "emphasis", "pause"):
            assert 0.0 <= prosody[key] <= 1.0

    @pytest.mark.parametrize(
        "emotion",
        ["happy", "excited", "sad", "angry", "anxious", "tired", "curious", "focused", "mixed", "neutral"],
    )
    def test_tts_speed_inside_narrow_range(self, emotion):
        low, high = TTS_SPEED_RANGE
        speed = prosody_for_emotion(emotion, 1.0)["tts_speed"]
        assert low <= speed <= high
        assert 0.5 <= speed <= 2.0  # حد synthesize_voicetut الأوسع

    def test_cinematic_styles_exist_in_tts_module(self):
        import sys
        from pathlib import Path

        voice_dir = Path(__file__).resolve().parents[1] / "modules" / "voice"
        if str(voice_dir) not in sys.path:
            sys.path.insert(0, str(voice_dir))
        from luna_cinematic_tts import STYLES

        for prosody in EMOTION_PROSODY.values():
            assert prosody["cinematic_style"] in STYLES

    def test_emotions_are_acoustically_distinct(self):
        excited = prosody_for_emotion("excited", 1.0)
        sad = prosody_for_emotion("sad", 1.0)
        assert excited["pace"] > sad["pace"]
        assert excited["energy"] > sad["energy"]
        assert excited["tts_speed"] > sad["tts_speed"]
        assert sad["pause"] > excited["pause"]


class TestConfidenceBlending:
    def test_zero_confidence_collapses_to_neutral(self):
        for emotion in EMOTION_PROSODY:
            prosody = prosody_for_emotion(emotion, 0.0)
            neutral = prosody_for_emotion("neutral", 1.0)
            assert prosody["pace"] == neutral["pace"]
            assert prosody["energy"] == neutral["energy"]
            assert prosody["emphasis"] == neutral["emphasis"]
            assert prosody["pause"] == neutral["pause"]

    def test_blending_moves_monotonically_toward_target(self):
        weak = prosody_for_emotion("excited", 0.4)
        strong = prosody_for_emotion("excited", 1.0)
        neutral = prosody_for_emotion("neutral", 1.0)
        assert weak["pace"] < strong["pace"]
        assert weak["energy"] < strong["energy"]
        assert neutral["energy"] < weak["energy"]

    def test_out_of_range_confidence_is_clamped(self):
        assert prosody_for_emotion("sad", 5.0) == prosody_for_emotion("sad", 1.0)
        assert prosody_for_emotion("sad", -2.0) == prosody_for_emotion("sad", 0.0)

    def test_repeated_analysis_is_deterministic(self):
        assert prosody_for_emotion("curious", 0.7) == prosody_for_emotion("curious", 0.7)


class TestSafety:
    @pytest.mark.parametrize("emotion", [None, "", "غير معروف", 123])
    def test_unknown_or_invalid_emotion_is_safe(self, emotion):
        prosody = prosody_for_emotion(emotion, 0.9)
        assert prosody["emotion"] == "neutral"
        assert prosody["cinematic_style"] == "formal"

    def test_matching_is_case_insensitive(self):
        assert prosody_for_emotion("HAPPY", 1.0)["emotion"] == "happy"
        assert prosody_for_emotion(" SAD ", 1.0)["emotion"] == "sad"

    def test_none_confidence_is_treated_as_zero(self):
        prosody = prosody_for_emotion("happy", None)
        neutral = prosody_for_emotion("neutral", 1.0)
        assert prosody["pace"] == neutral["pace"]

    def test_real_engine_results_map_without_crash(self):
        from loky_emotional_intelligence import LOKYEmotionalIntelligenceEngine

        engine = LOKYEmotionalIntelligenceEngine()
        for text in ("مبسوط جدا", "زعلان اووي", "خطة جديدة ننفذها", "ليه كده؟", ""):
            result = engine.analyze_text(text)
            prosody_for_emotion(result.emotion, result.confidence)


class TestApplyIntegration:
    def test_applies_values_to_target(self):
        recorder = ProsodyRecorder()
        assert apply_emotion_prosody(recorder, "excited", 1.0) is True
        assert len(recorder.calls) == 1
        call = recorder.calls[0]
        assert call["pace"] == pytest.approx(prosody_for_emotion("excited")["pace"])

    def test_missing_target_or_method_returns_false(self):
        assert apply_emotion_prosody(None, "happy") is False
        assert apply_emotion_prosody(object(), "happy") is False

    def test_failing_target_never_raises(self):
        class Broken:
            def set_speech_prosody(self, **kwargs):
                raise RuntimeError("انفجر العرض")

        assert apply_emotion_prosody(Broken(), "sad") is False

    def test_real_behavior_engine_accepts_all_emotions(self):
        from luna_avatar_behavior import LunaAvatarBehaviorEngine

        engine = LunaAvatarBehaviorEngine()
        for emotion in EMOTION_PROSODY:
            assert apply_emotion_prosody(engine, emotion, 1.0) is True
