"""اختبارات luna_tfidf — دفعة w6."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tfidf import (
    cosine_similarity,
    doc_freq,
    idf,
    keywords,
    similar_docs,
    term_freq,
    tfidf_matrix,
    tfidf_vector,
    top_terms,
)

DOCS = [
    "القط يحب الحليب".split(),
    "الكلب يحب اللعب".split(),
    "القط والكلب صديقان".split(),
]


def test_term_freq_sums_to_one():
    tf = term_freq(DOCS[0])
    assert abs(sum(tf.values()) - 1.0) < 1e-9
    assert tf["القط"] == 0.25


def test_term_freq_empty():
    assert term_freq([]) == {}


def test_doc_freq():
    df = doc_freq(DOCS)
    assert df["القط"] == 2
    assert df["يحب"] == 2
    assert df["الحليب"] == 1


def test_idf_rarer_terms_higher():
    scores = idf(DOCS)
    assert scores["الحليب"] > scores["يحب"]


def test_idf_smooth_floor():
    scores = idf(DOCS)
    assert all(v >= 1.0 for v in scores.values())


def test_idf_unsmoothed_can_be_zero():
    scores = idf(DOCS, smooth=False)
    common = [t for t, v in scores.items() if abs(v) < 1e-9]
    assert "يحب" in common


def test_tfidf_vector_ranks_rare_higher():
    vec = tfidf_vector(DOCS[0], DOCS)
    top = top_terms(vec, limit=4)
    terms = [t for t, _w in top]
    assert "الحليب" in terms[:3]


def test_tfidf_matrix_shapes():
    matrix = tfidf_matrix(DOCS)
    assert len(matrix) == 3
    assert all(abs(sum(v.values())) > 0 for v in matrix)


def test_cosine_identical_and_orthogonal():
    vec = tfidf_vector(DOCS[0], DOCS)
    assert abs(cosine_similarity(vec, vec) - 1.0) < 1e-9
    assert cosine_similarity({}, {"أ": 1.0}) == 0.0


def test_cosine_different_docs_less_than_one():
    matrix = tfidf_matrix(DOCS)
    score = cosine_similarity(matrix[0], matrix[1])
    assert 0.0 <= score < 1.0


def test_similar_docs_excludes_self():
    result = similar_docs(DOCS, index=0, limit=2)
    assert all(j != 0 for j, _s in result)
    assert len(result) == 2


def test_similar_docs_invalid_index():
    try:
        similar_docs(DOCS, index=9)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_keywords():
    kws = keywords(" ".join(DOCS[0]), corpus=DOCS, limit=2)
    assert len(kws) == 2
    assert "الحليب" in kws
