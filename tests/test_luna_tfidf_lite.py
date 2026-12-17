"""اختبارات luna_tfidf_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tfidf_lite import (
        inverse_document_frequency,
        term_frequency,
        tfidf_matrix,
        tfidf_vector,
        tokenize,
        top_tfidf_terms,
)


DOCS = ["قطة تلعب", "كلب يجري", "قطة نائمة"]


def test_tokenize():
        assert tokenize("Hello, World") == ["hello", "world"]
        assert tokenize("") == []


def test_term_frequency():
        tf = term_frequency("a b a")
        assert tf == {"a": 2 / 3, "b": 1 / 3}
        assert term_frequency("") == {}


def test_idf_rare_terms_higher():
        idf = inverse_document_frequency(DOCS)
        assert idf["قطة"] < idf["كلب"]


def test_idf_empty_docs():
        try:
                inverse_document_frequency([])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_tfidf_vector():
        idf = inverse_document_frequency(DOCS)
        vector = tfidf_vector(DOCS[0], idf)
        assert abs(sum(vector.values())) > 0


def test_tfidf_matrix_shape():
        matrix = tfidf_matrix(DOCS)
        assert len(matrix) == 3


def test_top_terms():
        top = top_tfidf_terms(DOCS[0], DOCS, count=2)
        assert len(top) == 2
        assert top[0][1] >= top[1][1]
