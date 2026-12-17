"""luna_ngram — توليد الأحادي والثنائي والثلاثي للكلمات والأحرف.

مع تصفية وقاموس تكرارات. مكتبة قياسية فقط، بلا اعتماديات.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def word_ngrams(tokens, n=2):
    "قائمة n-grams كلمات؛ القوائم داخل tuples."
    if n < 1:
        raise ValueError("n must be >= 1")
    tokens = list(tokens)
    if len(tokens) < n:
        return []
    return [tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


def char_ngrams(text, n=3, pad=False):
    "قائمة n-grams أحرف مع حشو اختياري بالبداية والنهاية."
    if n < 1:
        raise ValueError("n must be >= 1")
    data = str(text or "")
    if pad:
        data = " " * (n - 1) + data + " " * (n - 1)
    if len(data) < n:
        return []
    return [data[i:i + n] for i in range(len(data) - n + 1)]


def all_ngrams(tokens, min_n=1, max_n=3):
    "كل أحجام من min إلى max مدمجة."
    if min_n < 1 or max_n < min_n:
        raise ValueError("invalid n range")
    out = []
    for n in range(min_n, max_n + 1):
        out.extend(word_ngrams(tokens, n))
    return out


def ngram_counts(items):
    "قاموس تكرار n-grams مع الحفاظ على النصية."
    counts = {}
    for item in items:
        key = " ".join(item) if isinstance(item, tuple) else str(item)
        counts[key] = counts.get(key, 0) + 1
    return counts


def top_ngrams(tokens, n=2, limit=10, stopwords=()):
    "أعلى n-grams تكرارًا مع إمكانية استبعاد كلمات وقف داخلها."
    stop = set(stopwords)
    grams = [g for g in word_ngrams(tokens, n) if not any(w in stop for w in g)]
    counts = ngram_counts(grams)
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]


def overlap(a_grams, b_grams):
    "نسبة تشابه مجموعتي n-grams (Jaccard)."
    set_a = set(a_grams)
    set_b = set(b_grams)
    if not set_a and not set_b:
        return 1.0
    union = set_a | set_b
    if not union:
        return 0.0
    return len(set_a & set_b) / len(union)


def similarity_text(a, b, n=2):
    "تشابه نصين عبر ثنائيات الكلمات."
    grams_a = word_ngrams(a.split(), n)
    grams_b = word_ngrams(b.split(), n)
    return overlap(grams_a, grams_b)


def skip_bigrams(tokens, skip=1):
    "ثنائيات متخطية بمسافة (skip-grams)."
    tokens = list(tokens)
    out = []
    for i in range(len(tokens)):
        for j in range(i + 1, min(i + skip + 2, len(tokens))):
            out.append((tokens[i], tokens[j]))
    return out


def distinct_n_ratio(tokens, n=2):
    "نسبة التفرد: عدد n-grams الفريدة على الكلية."
    grams = word_ngrams(tokens, n)
    if not grams:
        return 0.0
    return len(set(grams)) / len(grams)


__all__ = [
    "word_ngrams", "char_ngrams", "all_ngrams", "ngram_counts",
    "top_ngrams", "overlap", "similarity_text", "skip_bigrams",
    "distinct_n_ratio",
]
