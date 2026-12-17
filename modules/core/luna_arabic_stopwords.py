"""luna_arabic_stopwords — قائمة كلمات وقف عربية مع تصفية وعدّ.

قائمة مدمجة شائعة + إضافة مخصصة + تصفية قوائم كلمات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_BASE = {
    "في", "من", "على", "إلى", "عن", "مع", "هذا", "هذه", "ذلك", "تلك",
    "الذي", "التي", "الذين", "هو", "هي", "هم", "هن", "أنا", "أنت", "نحن",
    "كان", "كانت", "يكون", "تكون", "قد", "لقد", "ما", "لا", "لم", "لن",
    "إن", "أن", "كأن", "لكن", "ثم", "أو", "أم", "بل", "حتى", "كل",
    "بعض", "جميع", "عند", "عندما", "حين", "كما", "بين", "خلال", "بعد",
    "قبل", "فوق", "تحت", "أمام", "خلف", "نحو", "حول", "ضد", "غير",
    "هل", "يا", "أي", "أيها", "أيضا", "فقط", "حاليا", "دائما", "أبدا",
    "كثير", "قليل", "جدا", "ربما", "بالطبع", "لماذا", "كيف", "متى",
    "أين", "منه", "منها", "فيه", "فيها", "عليه", "عليها", "له", "لها",
}


def _norm(word):
    from modules.core.luna_arabic_normalize import full_normalize
    return full_normalize(word)


class StopWords:
    "مجموعة كلمات وقف قابلة للتخصيص مع مطابقة مطبّعة."

    def __init__(self, extra=(), use_default=True):
        self._words = set()
        if use_default:
            self._words.update(_BASE)
        for word in extra:
            self.add(word)

    def add(self, word):
        "يضيف كلمة أو عدة كلمات مفصولة بمسافات."
        for part in str(word).split():
            self._words.add(_norm(part))

    def discard(self, word):
        "يزيل كلمة."
        self._words.discard(_norm(word))

    def __contains__(self, word):
        return _norm(word) in self._words

    def __len__(self):
        return len(self._words)

    def is_stop(self, word):
        "هل الكلمة وقفًا؟"
        return _norm(word) in self._words


DEFAULT = StopWords()


def filter_tokens(tokens, stopwords=None):
    "يرشح قائمة كلمات إزالة الوقف."
    sw = stopwords if stopwords is not None else DEFAULT
    return [t for t in tokens if not sw.is_stop(t)]


def filter_text(text, stopwords=None):
    "يرشح نصًا كاملًا بعد التقسيم على مسافات."
    tokens = str(text or "").split()
    return " ".join(filter_tokens(tokens, stopwords))


def stop_ratio(tokens, stopwords=None):
    "نسبة كلمات الوقف في قائمة."
    if not tokens:
        return 0.0
    sw = stopwords if stopwords is not None else DEFAULT
    stops = sum(1 for t in tokens if sw.is_stop(t))
    return stops / len(tokens)


def count_stopwords(tokens, stopwords=None):
    "عدد كلمات الوقف."
    sw = stopwords if stopwords is not None else DEFAULT
    return sum(1 for t in tokens if sw.is_stop(t))


def split_stop_content(tokens, stopwords=None):
    "يقسم إلى (كلمات وقف، كلمات محتوى)."
    sw = stopwords if stopwords is not None else DEFAULT
    stops, content = [], []
    for t in tokens:
        (stops if sw.is_stop(t) else content).append(t)
    return stops, content


def top_content_words(tokens, limit=10, stopwords=None):
    "أعلى الكلمات المحتوى تكرارًا."
    sw = stopwords if stopwords is not None else DEFAULT
    counts = {}
    for t in tokens:
        if sw.is_stop(t):
            continue
        counts[t] = counts.get(t, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]


__all__ = [
    "StopWords", "DEFAULT", "filter_tokens", "filter_text", "stop_ratio",
    "count_stopwords", "split_stop_content", "top_content_words",
]
