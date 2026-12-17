"""اختبارات luna_stopwords_ar — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stopwords_ar import (
        add_stopwords,
        content_words,
        filter_stopwords,
        filter_text,
        is_stopword,
        stopword_ratio,
)


def test_is_stopword():
        assert is_stopword("في") is True
        assert is_stopword("قطة") is False


def test_is_stopword_diacritics():
        assert is_stopword("\u0641\u0650\u064a") is True


def test_filter_stopwords():
        assert filter_stopwords(["في", "البيت", "قطة"]) == ["البيت", "قطة"]


def test_filter_text():
        out = filter_text("هذا كتاب مفيد")
        assert out == ["كتاب", "مفيد"]


def test_stopword_ratio():
        assert stopword_ratio("في البيت") == 0.5
        assert stopword_ratio("") == 0.0


def test_add_stopwords():
        extended = add_stopwords(["كلمة_جديدة"])
        assert "كلمة_جديدة" in extended
        assert "في" in extended


def test_content_words_dedup():
        assert content_words("قطة قطة في بيت") == ["قطة", "بيت"]
