# -*- coding: utf-8 -*-
"""اختبارات محرك الذكاء العاطفي LOKY.

تغطي: كشف المشاعر بالعربية المصرية والإنجليزية، النفي، المؤثرات،
المشاعر المختلطة، الأمان مع المدخلات الفارغة والقمامة، واكتمال الخرائط.
"""

from __future__ import annotations

import pytest

from loky_emotional_intelligence import (
    EmotionResult,
    LOKYEmotionalIntelligenceEngine,
    analyze_emotion,
)


@pytest.fixture()
def engine():
    return LOKYEmotionalIntelligenceEngine()


class TestEgyptianArabicEmotions:
    @pytest.mark.parametrize(
        "text,expected",
        [
            ("انا مبسوط جدا النهاردة", "happy"),
            ("الحلم اللي حققته رائع", "happy"),
            ("زعلان ومضايق من النتيجة", "sad"),
            ("ببكي من الفرحة", "sad"),
            ("قرفان من الموضوع ده", "angry"),
            ("قلقان وخايف من الامتحان", "anxious"),
            ("تعبان ومرهق من الشغل", "tired"),
            ("ممكن تشرح ليه حصل كده", "curious"),
            ("خلينا نشتغل وننفذ الخطة", "focused"),
            ("متحمس جدا يا سلام", "excited"),
        ],
    )
    def test_detects_expected_emotion(self, engine, text, expected):
        result = engine.analyze_text(text)
        assert result.emotion == expected
        assert result.confidence >= engine.confidence_threshold
        assert result.evidence, "لازم يكون فيه دليل كلمات على الشعور"

    def test_word_level_evidence(self, engine):
        result = engine.analyze_text("انا مبسوط النهاردة")
        assert "مبسوط" in result.evidence
        assert result.avatar_cue == "soft_smile"
        assert result.response_style == "ودود وإيجابي"


class TestEnglishEmotions:
    @pytest.mark.parametrize(
        "text,expected",
        [
            ("I am very happy with the result", "happy"),
            ("I am excited, lets go", "excited"),
            ("I feel sad and disappointed today", "sad"),
            ("I hate this noisy neighbor", "angry"),
            ("I am worried and scared about it", "anxious"),
            ("I am so tired and exhausted", "tired"),
            ("Can you explain why this happened", "curious"),
            ("Let us start and finish the plan", "focused"),
        ],
    )
    def test_detects_expected_emotion(self, engine, text, expected):
        result = engine.analyze_text(text)
        assert result.emotion == expected
        assert result.confidence >= engine.confidence_threshold


class TestNegation:
    @pytest.mark.parametrize(
        "text",
        [
            "مش مبسوط بالنتيجة",
            "انا مش قلقان خالص",
            "غير مبسوط بالوضع ده",
            "I am not happy about it",
            "I never feel sad about it",
        ],
    )
    def test_negated_emotion_is_not_reported(self, engine, text):
        result = engine.analyze_text(text)
        assert result.emotion != "happy"
        assert result.evidence == []

    def test_negation_window_is_three_words(self, engine):
        result = engine.analyze_text("مش عارف ليه انا زعلان")
        assert result.emotion == "sad"
        assert "زعلان" in result.evidence


class TestIntensifiers:
    @pytest.mark.parametrize("word", ["جدا", "اوي", "very", "really"])
    def test_intensifier_increases_score(self, engine, word):
        plain = engine.analyze_text("تعبان")
        boosted = engine.analyze_text(f"تعبان {word}")
        assert boosted.scores["tired"] > plain.scores["tired"]

    def test_intensifier_alone_does_not_match(self, engine):
        result = engine.analyze_text("جدا جدا")
        assert result.emotion == "neutral"


class TestMixedAndNeutral:
    def test_four_balanced_emotions_become_mixed(self, engine):
        result = engine.analyze_text("مبسوط زعلان قلقان تعبان")
        assert result.emotion == "mixed"
        assert result.confidence < engine.confidence_threshold
        assert result.avatar_cue == "neutral_listening"
        assert result.response_style == "متوازن ويسأل عند الحاجة"

    @pytest.mark.parametrize("text", ["", "      ", "!!!", "12345", "اتفقنا", "تمام نكمل"])
    def test_no_signal_is_neutral(self, engine, text):
        result = engine.analyze_text(text)
        assert result.emotion == "neutral"
        assert result.confidence == 0.0
        assert result.evidence == []
        assert all(score == 0.0 for score in result.scores.values())

    def test_none_input_is_safe(self, engine):
        result = engine.analyze_text(None)
        assert result.emotion == "neutral"

    def test_confidence_is_capped(self, engine):
        result = engine.analyze_text("مبسوط جدا جدا جدا ورائح? لا مبسوط")
        assert result.confidence <= 0.95


class TestNormalization:
    @pytest.mark.parametrize(
        "text",
        [
            "مُبْسُوط",
            "إني مبسوط",
            "أنا  مبسوط",
        ],
    )
    def test_diacritics_hamza_and_spacing_normalized(self, engine, text):
        result = engine.analyze_text(text)
        assert result.emotion == "happy"

    def test_normalize_is_idempotent(self):
        once = LOKYEmotionalIntelligenceEngine.normalize("أنا مُبْسوط!")
        twice = LOKYEmotionalIntelligenceEngine.normalize(once)
        assert once == twice


class TestMappings:
    def test_styles_and_cues_cover_all_emotions(self):
        expected = set(LOKYEmotionalIntelligenceEngine.EMOTIONS) | {
            "mixed",
            "neutral",
        }
        assert set(LOKYEmotionalIntelligenceEngine.RESPONSE_STYLES) == expected
        assert set(LOKYEmotionalIntelligenceEngine.AVATAR_CUES) == expected

    def test_every_cue_and_style_is_nonempty(self, engine):
        for emotion in set(LOKYEmotionalIntelligenceEngine.RESPONSE_STYLES):
            assert LOKYEmotionalIntelligenceEngine.RESPONSE_STYLES[emotion]
            assert LOKYEmotionalIntelligenceEngine.AVATAR_CUES[emotion]


class TestModuleEntryPoint:
    def test_module_function_returns_result_object(self):
        result = analyze_emotion("انا مبسوط")
        assert isinstance(result, EmotionResult)
        assert result.emotion == "happy"

    def test_class_method_returns_full_dict(self):
        result = LOKYEmotionalIntelligenceEngine().analyze_emotion("انا مبسوط")
        assert set(result) == {
            "emotion",
            "confidence",
            "scores",
            "response_style",
            "avatar_cue",
            "evidence",
        }
        assert result["emotion"] == "happy"

    def test_repeated_analysis_is_deterministic(self):
        first = analyze_emotion("زعلان ومضايق")
        second = analyze_emotion("زعلان ومضايق")
        assert first == second


class TestVoiceFeatures:
    def test_missing_features_report_unavailable(self, engine):
        result = engine.analyze_voice_features()
        assert result["available"] is False
        assert result["signals"] == {}
        assert result["message"]

    def test_only_allowed_numeric_signals_pass(self, engine):
        result = engine.analyze_voice_features(
            {
                "energy": 0.4,
                "pitch_variability": 0.2,
                "speech_rate": 1.5,
                "forbidden": 9.9,
            }
        )
        assert result["available"] is True
        assert set(result["signals"]) == {
            "energy",
            "pitch_variability",
            "speech_rate",
        }

    def test_non_numeric_values_are_filtered(self, engine):
        result = engine.analyze_voice_features({"energy": "high"})
        assert result["available"] is False
