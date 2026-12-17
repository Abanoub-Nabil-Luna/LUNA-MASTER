"""اختبارات luna_common_words_filter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_common_words_filter import (
    common_words_in,
    content_words,
    keyword_density,
    remove_stopwords,
    stopword_ratio,
)


def test_remove_stopwords():
    assert remove_stopwords("the cat and dog") == ["cat", "dog"]
    assert remove_stopwords("Cat", stopwords={"cat"}) == []
    assert remove_stopwords("") == []


def test_content_words():
    assert content_words("to be or not") == ["not"]


def test_ratio():
    assert stopword_ratio("the cat") == 50.0
    assert stopword_ratio("") == 0.0
    assert stopword_ratio("cat dog") == 0.0


def test_common_words():
    texts = ["a b c", "a b d", "a x y"]
    assert common_words_in(texts, min_texts=2) == ["a", "b"]
    try:
        common_words_in(texts, min_texts=0)
        assert False
    except ValueError:
        pass


def test_density():
    assert keyword_density("cat dog cat", "cat") == 66.67
    assert keyword_density("", "cat") == 0.0
