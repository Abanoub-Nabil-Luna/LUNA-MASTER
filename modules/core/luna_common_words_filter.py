"""luna_common_words_filter — فلتر الكلمات الشائعة.

إزالة كلمات وقف شائعة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DEFAULT_STOPWORDS = frozenset({
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
    "of", "for", "with", "is", "are", "was", "were", "be", "been",
})


def remove_stopwords(text, stopwords=None):
        "يزيل كلمات الوقف."
        stop = DEFAULT_STOPWORDS if stopwords is None else frozenset(stopwords)
        return [word for word in str(text).split() if word.lower() not in stop]


def content_words(text, stopwords=None):
        "الكلمات المهمة بعد إزالة الوقف."
        return remove_stopwords(text, stopwords)


def stopword_ratio(text, stopwords=None):
        "نسبة كلمات الوقف."
        words = str(text).split()
        if not words:
                return 0.0
        stop = DEFAULT_STOPWORDS if stopwords is None else frozenset(stopwords)
        count = sum(1 for word in words if word.lower() in stop)
        return round(count * 100 / len(words), 2)


def common_words_in(texts, min_texts=2):
        "الكلمات المشتركة بين نصوص متعددة."
        if min_texts < 1:
                raise ValueError("min_texts must be >= 1")
        word_sets = [set(word.lower() for word in str(text).split()) for text in texts]
        counts = {}
        for word_set in word_sets:
                for word in word_set:
                        counts[word] = counts.get(word, 0) + 1
        return sorted(word for word, count in counts.items() if count >= min_texts)


def keyword_density(text, keyword):
        "كثافة كلمة مفتاحية بالنسبة المئوية."
        words = str(text).split()
        if not words:
                return 0.0
        count = sum(1 for word in words if word.lower() == str(keyword).lower())
        return round(count * 100 / len(words), 2)


__all__ = [
        "DEFAULT_STOPWORDS", "remove_stopwords", "content_words",
        "stopword_ratio", "common_words_in", "keyword_density",
]
