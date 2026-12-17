"""اختبارات luna_bag_of_words — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bag_of_words import (
        bag_of_words,
        cosine_from_bags,
        text_similarity,
        tokenize,
        vectorize,
        vectorize_all,
        vocabulary,
)


def test_tokenize():
        assert tokenize("Hello, World!") == ["hello", "world"]


def test_bag_of_words():
        assert bag_of_words("a b a") == {"a": 2, "b": 1}


def test_vocabulary():
        assert vocabulary(["cat dog", "dog bird"]) == ["bird", "cat", "dog"]


def test_vectorize():
        bag = bag_of_words("cat cat dog")
        assert vectorize("cat bird", ["bird", "cat", "dog"]) == [1, 1, 0]


def test_vectorize_all():
        texts = ["a b", "b c"]
        vocab, matrix = vectorize_all(texts)
        assert vocab == ["a", "b", "c"]
        assert matrix == [[1, 1, 0], [0, 1, 1]]


def test_cosine_identical():
        bag = bag_of_words("x y z")
        assert cosine_from_bags(bag, bag) == 1.0


def test_cosine_disjoint():
        assert cosine_from_bags({"a": 1}, {"b": 1}) == 0.0


def test_cosine_empty():
        assert cosine_from_bags({}, {"a": 1}) == 0.0


def test_text_similarity():
        assert text_similarity("قطة تلعب", "قطة تلعب") == 1.0
