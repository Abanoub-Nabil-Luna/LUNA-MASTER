"""اختبارات luna_arabic_stopwords — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_arabic_stopwords import (
    DEFAULT,
    StopWords,
    count_stopwords,
    filter_text,
    filter_tokens,
    split_stop_content,
    stop_ratio,
    top_content_words,
)


def test_default_contains_common():
    assert "في" in DEFAULT
    assert "من" in DEFAULT
    assert DEFAULT.is_stop("هذا") is True


def test_not_stop_content_word():
    assert DEFAULT.is_stop("برمجة") is False
    assert DEFAULT.is_stop("كتاب") is False


def test_norm_matching_alef_variants():
    assert DEFAULT.is_stop("إن") is True
    assert DEFAULT.is_stop("ان") is True
    assert DEFAULT.is_stop("إلى") is True
    assert DEFAULT.is_stop("الي") is True


def test_custom_stopwords_instance():
    sw = StopWords(extra=["خاصة"], use_default=False)
    assert sw.is_stop("خاصة") is True
    assert sw.is_stop("في") is False
    assert len(sw) == 1


def test_add_and_discard():
    sw = StopWords(use_default=False)
    sw.add("كلمة جديدة اختبار")
    assert len(sw) == 3
    sw.discard("جديدة")
    assert sw.is_stop("جديدة") is False
    assert len(sw) == 2


def test_filter_tokens():
    tokens = "في البداية كان الكود".split()
    assert filter_tokens(tokens) == ["البداية", "الكود"]


def test_filter_text():
    out = filter_text("هذا نص تجريبي مع كلمات الوقف")
    assert "هذا" not in out
    assert "نص" in out
    assert "تجريبي" in out


def test_stop_ratio():
    tokens = "في من على كتاب".split()
    assert stop_ratio(tokens) == 0.75
    assert stop_ratio([]) == 0.0


def test_count_stopwords():
    tokens = "في من كتاب قلم".split()
    assert count_stopwords(tokens) == 2


def test_split_stop_content():
    stops, content = split_stop_content("في المنزل كتاب".split())
    assert stops == ["في"]
    assert content == ["المنزل", "كتاب"]


def test_top_content_words():
    tokens = "برمجة لغة برمجة سيارة كتاب برمجة".split()
    top = top_content_words(tokens, limit=2)
    assert top[0] == ("برمجة", 3)
    assert len(top) == 2


def test_empty_handling():
    assert filter_tokens([]) == []
    assert filter_text("") == ""
    assert top_content_words([]) == []
