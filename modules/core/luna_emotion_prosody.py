# -*- coding: utf-8 -*-
"""جسر النبرة العاطفية لـ LUNA.

يترجم نتيجة محرك الذكاء العاطفي (loky_emotional_intelligence) إلى معاملات
نبرة رقمية محصورة تستخدمها:
- ``LunaAvatarBehaviorEngine.set_speech_prosody`` (pace/energy/emphasis/pause)
- ``loky_speech.synthesize_voicetut`` (speed)
- ``luna_cinematic_tts.plan_narration`` (نمط السرد)

القيم تقديرية وعرضية بحتة؛ لا تقيس نبرة صوتية حقيقية ولا تغيّر النص.
"""

from __future__ import annotations

from typing import Any, Dict

# مدى القيم المقبولة في set_speech_prosody (انظر luna_avatar_behavior.py).
PACE_RANGE = (0.65, 1.5)
CUE_RANGE = (0.0, 1.0)

# مدى speed في synthesize_voicetut هو [0.5, 2.0]، ونقيد النبرة العاطفية
# إلى نطاق أضيق حتى يبقى الكلام طبيعيًا.
TTS_SPEED_RANGE = (0.85, 1.2)

_NEUTRAL = {
    "pace": 1.0,
    "energy": 0.15,
    "emphasis": 0.0,
    "pause": 0.25,
    "tts_speed": 1.0,
    "cinematic_style": "formal",
}

# مرتبة بروح RESPONSE_STYLES في محرك الذكاء العاطفي:
# وودود، حماسي، متعاطف، هادئ، مطمئن، مختصر، تفسيري، عملي.
EMOTION_PROSODY: Dict[str, Dict[str, Any]] = {
    "happy": {
        "pace": 1.08,
        "energy": 0.5,
        "emphasis": 0.3,
        "pause": 0.15,
        "tts_speed": 1.05,
        "cinematic_style": "warm",
    },
    "excited": {
        "pace": 1.3,
        "energy": 0.85,
        "emphasis": 0.6,
        "pause": 0.0,
        "tts_speed": 1.15,
        "cinematic_style": "warm",
    },
    "sad": {
        "pace": 0.8,
        "energy": 0.2,
        "emphasis": 0.1,
        "pause": 0.45,
        "tts_speed": 0.9,
        "cinematic_style": "warm",
    },
    "angry": {
        "pace": 1.0,
        "energy": 0.6,
        "emphasis": 0.5,
        "pause": 0.3,
        "tts_speed": 1.0,
        "cinematic_style": "formal",
    },
    "anxious": {
        "pace": 1.05,
        "energy": 0.35,
        "emphasis": 0.15,
        "pause": 0.25,
        "tts_speed": 1.0,
        "cinematic_style": "formal",
    },
    "tired": {
        "pace": 0.85,
        "energy": 0.1,
        "emphasis": 0.0,
        "pause": 0.35,
        "tts_speed": 0.9,
        "cinematic_style": "warm",
    },
    "curious": {
        "pace": 1.05,
        "energy": 0.4,
        "emphasis": 0.25,
        "pause": 0.3,
        "tts_speed": 1.0,
        "cinematic_style": "tutorial",
    },
    "focused": {
        "pace": 1.0,
        "energy": 0.3,
        "emphasis": 0.2,
        "pause": 0.2,
        "tts_speed": 1.0,
        "cinematic_style": "tutorial",
    },
    "mixed": {
        "pace": 0.95,
        "energy": 0.2,
        "emphasis": 0.1,
        "pause": 0.3,
        "tts_speed": 0.97,
        "cinematic_style": "formal",
    },
    "neutral": dict(_NEUTRAL),
}

_INT_KEYS = ("pace", "energy", "emphasis", "pause", "tts_speed")


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, float(value)))


def prosody_for_emotion(emotion: Any, confidence: float = 1.0) -> Dict[str, Any]:
    """أعد معاملات النبرة لشعور معين مع تمييع بالثقة نحو الحيادي.

    الشعور غير المعروف يعامَل كحيادي (سلوك آمن)، والثقة خارج [0, 1] تُحصر.
    """
    target = EMOTION_PROSODY.get(str(emotion or "").strip().lower(), _NEUTRAL)
    matched = "neutral" if target is _NEUTRAL else next(key for key, value in EMOTION_PROSODY.items() if value is target)
    weight = _clamp(confidence if confidence is not None else 0.0, 0.0, 1.0)

    prosody: Dict[str, Any] = {}
    for key in _INT_KEYS:
        value = _NEUTRAL[key] + (target[key] - _NEUTRAL[key]) * weight
        low, high = PACE_RANGE if key == "pace" else (TTS_SPEED_RANGE if key == "tts_speed" else CUE_RANGE)
        prosody[key] = round(_clamp(value, low, high), 3)
    prosody["cinematic_style"] = target["cinematic_style"]
    prosody["emotion"] = matched
    return prosody


def apply_emotion_prosody(target: Any, emotion: Any, confidence: float = 1.0) -> bool:
    """طبّق النبرة على كائن يعرض ``set_speech_prosody`` دون أي استثناء."""
    if target is None or not hasattr(target, "set_speech_prosody"):
        return False
    prosody = prosody_for_emotion(emotion, confidence)
    try:
        target.set_speech_prosody(
            pace=prosody["pace"],
            energy=prosody["energy"],
            emphasis=prosody["emphasis"],
            pause=prosody["pause"],
        )
    except Exception:
        return False
    return True


__all__ = [
    "EMOTION_PROSODY",
    "TTS_SPEED_RANGE",
    "PACE_RANGE",
    "apply_emotion_prosody",
    "prosody_for_emotion",
]
