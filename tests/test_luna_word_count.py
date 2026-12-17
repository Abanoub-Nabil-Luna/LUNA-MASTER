"""اختبارات luna_word_count — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_word_count import (
    avg_word_length,
    count_chars,
    count_lines,
    count_paragraphs,
    count_words,
    clean_word,
    keyword_density,
    longest_line,
    ngrams,
    reading_time,
    shortest_word,
    text_summary,
    unique_word_count,
    vocabulary_richness,
    words,
)


DOC = "السطر الأول هنا.\n\nالسطر الثاني فيه كلمات أكثر."


def test_words():
    assert words("مرحبا بالعالم") == ["مرحبا", "بالعالم"]
    assert words("") == []


def test_clean_word():
    assert clean_word("«كتاب».") == "كتاب"


def test_count_words():
    assert count_words(DOC) == 9
    assert count_words("") == 0


def test_count_lines():
    assert count_lines(DOC) == 2
    assert count_lines("a\n\nb") == 2


def test_count_paragraphs():
    assert count_paragraphs(DOC) == 2
    assert count_paragraphs("فقط فقرة") == 1


def test_count_chars():
    assert count_chars("ab c") == 4
    assert count_chars("ab c", with_spaces=False) == 3


def test_reading_time():
    assert reading_time("كلمة " * 400) == 2
    assert reading_time("كلمة") == 1


def test_reading_time_bad():
    try:
        reading_time("x", wpm=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_longest_line():
    assert longest_line(DOC) == "السطر الثاني فيه كلمات أكثر."
    assert longest_line("") == ""


def test_shortest_word():
    assert shortest_word("كلمات في سطر") == "في"
    assert shortest_word("") == ""


def test_avg_word_length():
    assert avg_word_length("abc de") == 2.5
    assert avg_word_length("") == 0.0


def test_text_summary():
    out = text_summary("سطر واحد")
    assert out["words"] == 2
    assert out["paragraphs"] == 1


def test_ngrams():
    assert ngrams("أ ب ج", 2) == ["أ ب", "ب ج"]
    assert ngrams("أ ب", 3) == []


def test_keyword_density():
    assert keyword_density("قلم قلم كتاب", "قلم") == 66.67


def test_unique_word_count():
    assert unique_word_count("قلم قلم كتاب") == 2


def test_vocabulary_richness():
    assert vocabulary_richness("قلم قلم") == 0.5
    assert vocabulary_richness("") == 0.0
