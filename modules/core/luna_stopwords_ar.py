"""luna_stopwords_ar — كلمات وقف عربية وتصفية.

قائمة أساسية وفلاتر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ARABIC_STOPWORDS = frozenset([
        "في", "من", "على", "عن", "إلى", "مع", "هذا", "هذه", "ذلك", "تلك",
        "التي", "الذي", "الذين", "ما", "لا", "لم", "لن", "أن", "إن", "كان",
        "كانت", "يكون", "هو", "هي", "هم", "نحن", "أنا", "أنت", "كل", "بعض",
        "قد", "بين", "حتى", "أو", "ثم", "أيضًا", "كما", "عند", "عندما",
])

AR_DIACRITICS = set("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652")


def is_stopword(word):
        "هل الكلمة وقفًا؟"
        return _normalize(str(word)) in ARABIC_STOPWORDS


def _normalize(word):
        "تطبيع بسيط."
        word = "".join(ch for ch in str(word) if ch not in AR_DIACRITICS)
        return word.replace("\u0623", "\u0627").replace("\u0625", "\u0627").replace("\u0622", "\u0627").replace("\u0649", "\u064a")


def filter_stopwords(words):
        "يزيل كلمات الوقف من قائمة."
        return [w for w in words if not is_stopword(w)]


def filter_text(text):
        "يزيل كلمات الوقف من نص."
        return [w for w in str(text).split() if not is_stopword(w)]


def stopword_ratio(text):
        "نسبة كلمات الوقف في نص."
        words = str(text).split()
        if not words:
                return 0.0
        count = sum(1 for w in words if is_stopword(w))
        return round(count / len(words), 4)


def add_stopwords(extra):
        "قائمة موسعة بكلمات إضافية."
        return set(ARABIC_STOPWORDS) | set(str(w) for w in extra)


def content_words(text):
        "الكلمات المهمة فقط (بلا وقف وبلا تكرار بالترتيب)."
        out = []
        for word in filter_text(text):
                normalized = _normalize(word)
                if normalized and normalized not in out:
                        out.append(normalized)
        return out


__all__ = [
        "is_stopword", "filter_stopwords", "filter_text",
        "stopword_ratio", "add_stopwords", "content_words",
]
