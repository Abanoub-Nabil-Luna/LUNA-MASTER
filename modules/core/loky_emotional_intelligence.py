"""
LOKY Emotional Intelligence Engine
----------------------------------
محرك مبدئي لفهم الحالة العاطفية من النص وتحديد أسلوب الرد
وإشارات تعبير مجردة يمكن لنظام الافتار الحالي استخدامها.

لا يشخّص حالات نفسية.
النتائج تقديرية وليست حقائق مؤكدة.
لا يحلل الصوت الخام.
لا يغيّر الواجهة أو الافتار أو الأنيميشن أو الذاكرة.
"""

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
import re
import unicodedata


@dataclass
class EmotionResult:
    emotion: str
    confidence: float
    scores: Dict[str, float]
    response_style: str
    avatar_cue: str
    evidence: List[str]

    def to_dict(self):
        return asdict(self)


class LOKYEmotionalIntelligenceEngine:

    EMOTIONS = {
        "happy": [
            "فرحان", "مبسوط", "سعيد", "فرحة",
            "رائع", "جميل", "ممتاز", "happy",
            "glad", "great", "awesome"
        ],
        "excited": [
            "متحمس", "حماس", "مش قادر استنى",
            "يا سلام", "excited", "amazing",
            "can't wait", "lets go"
        ],
        "sad": [
            "زعلان", "حزين", "مضايق", "مخنوق",
            "محبط", "بائس", "ببكي", "sad",
            "upset", "disappointed", "crying"
        ],
        "angry": [
            "غضبان", "عصبي", "مستفز", "قرفان",
            "كرهت", "غبي", "angry", "furious",
            "annoyed", "hate"
        ],
        "anxious": [
            "قلقان", "خايف", "متوتر", "مرعوب",
            "قلق", "مش مطمن", "anxious",
            "worried", "scared", "nervous"
        ],
        "tired": [
            "تعبان", "مرهق", "زهقان", "نعسان",
            "مجهد", "tired", "exhausted",
            "sleepy", "drained"
        ],
        "curious": [
            "عايز اعرف", "ازاي", "ليه",
            "ممكن تشرح", "فضولي", "curious",
            "how", "why", "explain"
        ],
        "focused": [
            "ركز", "خلينا نشتغل", "نبدأ",
            "عايز اخلص", "خطة", "نفذ",
            "focus", "start", "finish", "implement"
        ]
    }

    RESPONSE_STYLES = {
        "happy": "ودود وإيجابي",
        "excited": "حماسي ومشجع",
        "sad": "متعاطف وهادئ",
        "angry": "هادئ ومباشر دون مجادلة",
        "anxious": "مطمئن ومنظم خطوة بخطوة",
        "tired": "مختصر وخفيف",
        "curious": "تفسيري ويشجع الاستكشاف",
        "focused": "عملي ومنظم",
        "mixed": "متوازن ويسأل عند الحاجة",
        "neutral": "طبيعي ومتوازن"
    }

    AVATAR_CUES = {
        "happy": "soft_smile",
        "excited": "bright_expression",
        "sad": "gentle_concern",
        "angry": "calm_neutral",
        "anxious": "reassuring_expression",
        "tired": "subtle_low_energy",
        "curious": "curious_expression",
        "focused": "attentive_expression",
        "mixed": "neutral_listening",
        "neutral": "neutral_listening"
    }

    NEGATIONS = {
        "مش", "مو", "ليس", "لست", "غير",
        "not", "no", "never", "don't",
        "didn't", "isn't"
    }

    def __init__(self, confidence_threshold=0.18):
        self.confidence_threshold = confidence_threshold

    @staticmethod
    def normalize(text):
        text = unicodedata.normalize("NFKC", str(text)).lower()
        text = re.sub(r"[ًٌٍَُِّْـ]", "", text)

        text = text.translate(str.maketrans({
            "أ": "ا",
            "إ": "ا",
            "آ": "ا",
            "ى": "ي",
            "ؤ": "و",
            "ئ": "ي"
        }))

        text = re.sub(r"[^\w\s']", " ", text)
        return re.sub(r"\s+", " ", text).strip()

    @classmethod
    def is_negated(cls, text, position):
        previous_words = text[:position].split()[-3:]
        negations = {
            cls.normalize(word) for word in cls.NEGATIONS
        }
        return any(word in negations for word in previous_words)

    @classmethod
    def find_matches(cls, text, words):
        matches = []

        for word in words:
            normalized_word = cls.normalize(word)

            pattern = (
                r"(?<!\w)" +
                re.escape(normalized_word) +
                r"(?!\w)"
            )

            for match in re.finditer(pattern, text):
                if not cls.is_negated(text, match.start()):
                    matches.append(word)
                    break

        return matches

    def analyze_text(self, text):
        normalized = self.normalize(text)

        scores = {}
        evidence = {}

        for emotion, words in self.EMOTIONS.items():
            matches = self.find_matches(normalized, words)
            evidence[emotion] = matches

            score = float(len(matches))

            intensifiers = [
                "جدا", "اوي", "very", "really"
            ]

            if score and any(
                self.normalize(item) in normalized
                for item in intensifiers
            ):
                score *= 1.25

            scores[emotion] = score

        ranked = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        if not ranked or ranked[0][1] == 0:
            emotion = "neutral"
            confidence = 0.0

        else:
            top, top_score = ranked[0]
            second = ranked[1][1]
            total = sum(scores.values()) or 1.0

            confidence = min(
                0.95,
                (top_score / total) *
                (
                    0.55 +
                    0.45 *
                    (top_score - second) /
                    max(top_score, 1.0)
                )
            )

            emotion = (
                top
                if confidence >= self.confidence_threshold
                else "mixed"
            )

        matched = (
            evidence.get(ranked[0][0], [])
            if ranked and ranked[0][1]
            else []
        )

        return EmotionResult(
            emotion=emotion,
            confidence=round(confidence, 3),
            scores=scores,
            response_style=self.RESPONSE_STYLES[emotion],
            avatar_cue=self.AVATAR_CUES[emotion],
            evidence=matched
        )

    def analyze_voice_features(
        self,
        features: Optional[Dict[str, float]] = None
    ):
        if not features:
            return {
                "available": False,
                "message": "لا توجد خصائص صوتية جاهزة؛ الوحدة لا تعالج الصوت الخام.",
                "signals": {}
            }

        allowed = [
            "energy",
            "pitch_variability",
            "speech_rate"
        ]

        signals = {
            key: float(features[key])
            for key in allowed
            if key in features
            and isinstance(features[key], (int, float))
        }

        return {
            "available": bool(signals),
            "message": "إشارات صوتية رقمية تقديرية.",
            "signals": signals
        }

    def analyze_emotion(self, text):
        return self.analyze_text(text).to_dict()


def analyze_emotion(text):
    return LOKYEmotionalIntelligenceEngine().analyze_text(text)


__all__ = [
    "EmotionResult",
    "LOKYEmotionalIntelligenceEngine",
    "analyze_emotion"
]
