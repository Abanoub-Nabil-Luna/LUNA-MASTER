"""Tests for the thin VEIO-to-MotionEngine answer adapter."""
from luna_avatar_director import build_motionengine_answers, build_qt_fallback_cues


def choices(decision):
    return decision["answers"]


def test_user_sadness_is_mapped_to_tender_listening_not_a_sad_mirror():
    decision = build_motionengine_answers("user", "sad", 0.91, "أنا زعلان")
    answer = choices(decision)

    assert decision["speaker"] == "user"
    assert answer["expression"]["choice"] == "tender"
    assert answer["head"]["choice"] == "tilt"
    assert answer["hands"]["choice"] == "none"
    assert answer["clear"]["noul"] == 1


def test_user_anger_is_mapped_to_calm_concern():
    answer = choices(build_motionengine_answers("user", "angry", 0.88, "أنا غضبان"))
    assert answer["expression"]["choice"] == "tender"
    assert answer["head"]["choice"] == "tilt"


def test_avatar_uses_its_own_expression_mapping():
    answer = choices(build_motionengine_answers("avatar", "sad", 0.9, "أنا آسفة"))
    assert answer["expression"]["choice"] == "wistful"
    assert answer["head"]["choice"] == "tilt"


def test_low_confidence_is_preserved_for_upstream_motionengine_thresholds():
    decision = build_motionengine_answers("user", "curious", 0.12, "ممكن أفهم؟")
    answer = choices(decision)
    assert answer["expression"]["choice"] == "curious"
    assert answer["expression"]["confidence"] == 0.12
    assert answer["head"]["confidence"] == 0.12


def test_neutral_lines_map_to_none_without_forcing_a_face_or_gesture():
    answer = choices(build_motionengine_answers("avatar", "neutral", 0.95, "تمام"))
    assert answer["expression"]["choice"] == "none"
    assert answer["head"]["choice"] == "none"
    assert answer["hands"]["choice"] == "none"


def test_greeting_thanks_and_congratulations_have_semantic_answers():
    hello = choices(build_motionengine_answers("user", "neutral", 0.0, "صباح الخير يا لونا"))
    thanks = choices(build_motionengine_answers("avatar", "neutral", 0.0, "شكرًا إنك وضحتلي"))
    congrats = choices(build_motionengine_answers("avatar", "neutral", 0.0, "مبروك"))

    assert hello["expression"]["choice"] == "happy"
    assert hello["head"]["choice"] == "nod_small"
    assert hello["hands"]["choice"] == "wave"
    assert thanks["head"]["choice"] == "nod_small"
    assert congrats["expression"]["choice"] == "excited"
    assert congrats["hands"]["choice"] == "celebrate"


def test_invalid_speaker_is_rejected():
    try:
        build_motionengine_answers("system", "neutral", 1.0, "test")
    except ValueError as error:
        assert "speaker" in str(error)
    else:
        raise AssertionError("Unknown speaker must be rejected")

def test_qt_fallback_maps_motionengine_names_to_supported_cues():
    sad = build_motionengine_answers("user", "sad", 0.91, "أنا زعلان")
    sad_cues = build_qt_fallback_cues(sad)
    assert sad_cues == {
        "emotion": "tender",
        "confidence": 0.91,
        "head": "tilt",
        "hands": None,
    }

    greeting = build_motionengine_answers("user", "neutral", 0.0, "صباح الخير يا لونا")
    greeting_cues = build_qt_fallback_cues(greeting)
    assert greeting_cues["emotion"] == "happy"
    assert greeting_cues["head"] == "nod"
    assert greeting_cues["hands"] == "wave"

    avatar_anger = build_motionengine_answers("avatar", "angry", 0.88, "أنا غاضبة")
    assert build_qt_fallback_cues(avatar_anger)["emotion"] == "skeptical"

def test_qt_fallback_rejects_malformed_and_non_finite_values():
    import math

    assert build_qt_fallback_cues(None) == {
        "emotion": None, "confidence": 0.0, "head": None, "hands": None
    }
    assert build_qt_fallback_cues({"answers": None}) == {
        "emotion": None, "confidence": 0.0, "head": None, "hands": None
    }
    assert build_qt_fallback_cues({
        "answers": {
            "expression": {"choice": "happy", "confidence": math.nan},
            "head": None,
            "hands": {"choice": "wave"},
        }
    }) == {
        "emotion": "happy", "confidence": 0.0, "head": None, "hands": "wave"
    }

    assert build_qt_fallback_cues({
        "answers": {"expression": {"choice": "happy", "confidence": 8.0}}
    })["confidence"] == 1.0



def test_contextual_questions_and_confusion_trigger_soft_reactions():
    question = choices(build_motionengine_answers("user", "neutral", 0.0, "ازاي اعمل ده؟"))
    confusion = choices(build_motionengine_answers("avatar", "neutral", 0.0, "أنا مش فاهم المشكلة"))
    assert question["expression"]["choice"] == "curious"
    assert question["head"]["choice"] == "tilt"
    assert question["expression"]["confidence"] >= 0.62
    assert confusion["expression"]["choice"] == "tender"
    assert confusion["head"]["choice"] == "tilt"


def test_laughter_affection_and_goodbye_have_distinct_social_cues():
    laughter = choices(build_motionengine_answers("user", "neutral", 0.0, "هههه ده مضحك"))
    affection = choices(build_motionengine_answers("avatar", "neutral", 0.0, "بحبك"))
    goodbye = choices(build_motionengine_answers("avatar", "neutral", 0.0, "مع السلامة"))

    assert laughter["expression"]["choice"] == "happy"
    assert laughter["head"]["choice"] == "nod_small"
    assert affection["hands"]["choice"] == "hand_on_heart"
    assert goodbye["hands"]["choice"] == "wave"



def test_question_detection_requires_a_complete_word():
    ordinary = choices(build_motionengine_answers("user", "neutral", 0.0, "ده شيء سهل"))
    direct = choices(build_motionengine_answers("user", "neutral", 0.0, "هل ده سهل؟"))
    assert ordinary["expression"]["choice"] == "none"
    assert direct["expression"]["choice"] == "curious"



def test_ambiguous_surprise_embarrassment_and_one_sided_smile_have_specific_recipes():
    surprise = choices(build_motionengine_answers("avatar", "neutral", 0.0, "يا نهار أبيض!"))
    bashful = choices(build_motionengine_answers("avatar", "neutral", 0.0, "إنت بتكسفني"))
    skeptical = choices(build_motionengine_answers("avatar", "neutral", 0.0, "بجد؟"))

    assert surprise["expression"]["choice"] == "surprise"
    assert bashful["expression"]["choice"] == "embarrassed"
    assert bashful["hands"]["choice"] == "none"
    assert skeptical["expression"]["choice"] == "one_brow_left"
    assert skeptical["head"]["choice"] == "tilt"


def test_uncertain_avatar_uses_dedicated_uncertain_face_not_generic_sadness():
    answer = choices(build_motionengine_answers("avatar", "neutral", 0.0, "أنا مش متأكدة من الإجابة"))
    assert answer["expression"]["choice"] == "uncertain"
    assert answer["head"]["choice"] == "tilt"


def test_qt_fallback_maps_new_facial_beats_to_supported_soft_expressions():
    for expression, expected in (
        ("embarrassed", "embarrassed"),
        ("uncertain", "uncertain"),
        ("surprise", "surprised"),
        ("smirk_left", "smirk_left"),
        ("smirk_right", "smirk_right"),
        ("one_brow_left", "skeptical_smile"),
        ("one_brow_right", "skeptical_smile_right"),
    ):
        cues = build_qt_fallback_cues({
            "answers": {
                "expression": {"choice": expression, "confidence": 0.9},
                "head": {"choice": "none"},
                "hands": {"choice": "none"},
            }
        })
        assert cues["emotion"] == expected



def test_qt_fallback_keeps_left_and_right_smirk_recipes_asymmetric():
    for expression in ("smirk_left", "smirk_right", "skeptical_smile", "skeptical_smile_right", "embarrassed", "uncertain"):
        cue = build_qt_fallback_cues({
            "answers": {
                "expression": {"choice": expression, "confidence": 0.9},
                "head": {"choice": "none"},
                "hands": {"choice": "none"},
            }
        })
        assert cue["emotion"] == expression



def test_motionengine_facs_moods_are_not_collapsed_to_generic_qt_emotions():
    for expression in (
        "tender", "wistful", "skeptical", "amused", "shy",
        "pensive", "proud", "relieved", "confused", "nervous",
    ):
        cues = build_qt_fallback_cues({
            "answers": {
                "expression": {"choice": expression, "confidence": 0.9},
                "head": {"choice": "none"},
                "hands": {"choice": "none"},
            }
        })
        assert cues["emotion"] == expression


def test_playful_and_skeptical_text_uses_asymmetric_facs_recipes_without_repeating_one_side():
    left_brow = choices(build_motionengine_answers("avatar", "neutral", 0.0, "بجد؟", variation=0))
    right_brow = choices(build_motionengine_answers("avatar", "neutral", 0.0, "بجد؟", variation=1))
    left_smirk = choices(build_motionengine_answers("user", "neutral", 0.0, "حلوة دي", variation=0))
    right_smirk = choices(build_motionengine_answers("user", "neutral", 0.0, "حلوة دي", variation=1))
    skeptical = choices(build_motionengine_answers("user", "neutral", 0.0, "انت متأكد من ده؟"))

    assert left_brow["expression"]["choice"] == "one_brow_left"
    assert right_brow["expression"]["choice"] == "one_brow_right"
    assert left_smirk["expression"]["choice"] == "smirk_left"
    assert right_smirk["expression"]["choice"] == "smirk_right"
    assert skeptical["expression"]["choice"] == "skeptical_smile"
