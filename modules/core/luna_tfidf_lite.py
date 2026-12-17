"""luna_tfidf_lite — TF-IDF مبسط.

أوزان مصطلحات لمجموعة نصوص. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


def tokenize(text):
        "كلمات صغيرة."
        tokens = []
        current = []
        for char in str(text):
                if char.isalnum():
                        current.append(char.lower())
                elif current:
                        tokens.append("".join(current))
                        current = []
        if current:
                tokens.append("".join(current))
        return tokens


def term_frequency(text):
        "تكرار نسبي للمصطلح."
        tokens = tokenize(text)
        if not tokens:
                return {}
        counts = {}
        for token in tokens:
                counts[token] = counts.get(token, 0) + 1
        total = len(tokens)
        return {token: count / total for token, count in counts.items()}


def inverse_document_frequency(documents):
        "IDF لكل مصطلح."
        documents = list(documents)
        if not documents:
                raise ValueError("no documents")
        doc_freq = {}
        for document in documents:
                for token in set(tokenize(document)):
                        doc_freq[token] = doc_freq.get(token, 0) + 1
        total_docs = len(documents)
        return {
                token: math.log((total_docs + 1) / (count + 1)) + 1
                for token, count in doc_freq.items()
        }


def tfidf_vector(text, idf_map):
        "متجه tf-idf قاموسي."
        tf = term_frequency(text)
        return {token: round(weight * idf_map.get(token, 0.0), 6) for token, weight in tf.items()}


def tfidf_matrix(documents):
        "مصفوفة نصوص لمجموعة."
        idf = inverse_document_frequency(documents)
        return [tfidf_vector(document, idf) for document in documents]


def top_tfidf_terms(text, documents, count=3):
        "أعلى مصطلحات وزنًا لنص ضمن مجموعة."
        idf = inverse_document_frequency(documents)
        vector = tfidf_vector(text, idf)
        ranked = sorted(vector.items(), key=lambda pair: (-pair[1], pair[0]))
        return ranked[: max(0, int(count))]


__all__ = [
        "tokenize", "term_frequency", "inverse_document_frequency",
        "tfidf_vector", "tfidf_matrix", "top_tfidf_terms",
]
