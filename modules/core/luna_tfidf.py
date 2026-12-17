"""luna_tfidf — وزن TF-IDF مبسط لمجموعة مستندات نصية.

تكرارات، تردد مستند، وزن، وأعلى المصطلحات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math


def term_freq(tokens):
    "تكرار نسبي للمصطلحات في مستند."
    if not tokens:
        return {}
    counts = {}
    for t in tokens:
        counts[t] = counts.get(t, 0) + 1
    total = len(tokens)
    return {t: c / total for t, c in counts.items()}


def doc_freq(docs_tokens):
    "عدد المستندات التي يظهر فيها كل مصطلح."
    df = {}
    for tokens in docs_tokens:
        for t in set(tokens):
            df[t] = df.get(t, 0) + 1
    return df


def idf(docs_tokens, smooth=True):
    "معكوس تردد المستند (طبيعي أو مُنعّم)."
    n_docs = len(docs_tokens)
    if n_docs == 0:
        return {}
    df = doc_freq(docs_tokens)
    out = {}
    for t, count in df.items():
        if smooth:
            out[t] = _math.log((1 + n_docs) / (1 + count)) + 1.0
        else:
            out[t] = _math.log(n_docs / count)
    return out


def tfidf_vector(tokens, docs_tokens):
    "متجه tf-idf لمستند داخل مجموعة."
    idf_map = idf(docs_tokens)
    tf_map = term_freq(tokens)
    return {t: tf * idf_map.get(t, _math.log(1 + len(docs_tokens)) + 1.0) for t, tf in tf_map.items()}


def tfidf_matrix(docs_tokens):
    "مصفوفة القواميس لكل مستند."
    return [tfidf_vector(tokens, docs_tokens) for tokens in docs_tokens]


def top_terms(vector, limit=10):
    "أعلى مصطلحات وزنًا في متجه."
    return sorted(vector.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]


def cosine_similarity(vec_a, vec_b):
    "تشابه جيب التمام بين متجهين قاموسيين."
    dot = 0.0
    for t, w in vec_a.items():
        if t in vec_b:
            dot += w * vec_b[t]
    na = _math.sqrt(sum(w * w for w in vec_a.values()))
    nb = _math.sqrt(sum(w * w for w in vec_b.values()))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def similar_docs(docs_tokens, index=0, limit=3):
    "أكثر المستندات تشابهًا مع مستند مرجعي."
    matrix = tfidf_matrix(docs_tokens)
    if not 0 <= index < len(matrix):
        raise ValueError("index out of range")
    base = matrix[index]
    scores = []
    for j, vec in enumerate(matrix):
        if j == index:
            continue
        scores.append((j, cosine_similarity(base, vec)))
    scores.sort(key=lambda pair: (-pair[1], pair[0]))
    return scores[:limit]


def keywords(text, corpus=None, limit=5):
    "كلمات مفتاحية لنص واحد مقابل مجموعة (أو نفسه)."
    tokens = str(text or "").split()
    docs = corpus if corpus is not None else [tokens]
    vector = tfidf_vector(tokens, docs)
    return [t for t, _w in top_terms(vector, limit)]


__all__ = [
    "term_freq", "doc_freq", "idf", "tfidf_vector", "tfidf_matrix",
    "top_terms", "cosine_similarity", "similar_docs", "keywords",
]
