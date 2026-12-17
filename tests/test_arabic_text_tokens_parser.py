"""Tests for modules.knowledge.arabic_text (tokens + parser)."""

from modules.knowledge.arabic_text.tokens import (
    STOPWORDS,
    char_ngrams,
    filter_stopwords,
    jaccard,
    light_stem,
    ngrams,
    tokenize,
    tokenize_normalized,
)
from modules.knowledge.arabic_text.parser import (
    CommandHit,
    TimeOfDay,
    extract_command,
    extract_first_number,
    extract_quoted,
    extract_times,
    yes_no,
)


# ---------------- tokens ----------------

def test_tokenize_splits_words_and_ignores_punct():
    assert tokenize("مرحبا، يا عالم!") == ["مرحبا", "يا", "عالم"]


def test_tokenize_handles_mixed_arabic_latin():
    assert tokenize("افتح VS Code بقى") == ["افتح", "VS", "Code", "بقى"]


def test_tokenize_normalized_drops_stopwords():
    toks = tokenize_normalized("اريد ان افتح الملف في المجلد", drop_stopwords=True)
    assert "ان" not in toks
    assert "افتح" in toks
    assert "الملف" in toks


def test_stopword_list_is_frozen_and_reasonably_small():
    assert isinstance(STOPWORDS, frozenset)
    assert 50 <= len(STOPWORDS) <= 250


def test_filter_stopwords_removes_articles():
    assert filter_stopwords(["ال", "طعام", "في", "المطبخ"]) == ["طعام", "المطبخ"]


def test_light_stem_strips_article_and_suffix():
    assert light_stem("الطعامات") == "طعام"
    assert light_stem("المشغلين") == "مشغل"
    assert light_stem("كتاب") == "كتاب"


def test_ngrams_sizes():
    toks = ["ا", "ب", "ج", "د"]
    assert ngrams(toks, 2) == [("ا", "ب"), ("ب", "ج"), ("ج", "د")]
    assert ngrams(toks, 5) == []
    assert ngrams(["ا"], 2) == []


def test_char_ngrams_covers_normalized_text():
    grams = char_ngrams("مُحَمَّد", 3)
    assert grams  # something produced
    assert all(len(g) == 3 for g in grams)


def test_jaccard_bounds():
    assert jaccard(["ا", "ب"], ["ا", "ب"]) == 1.0
    assert jaccard(["ا"], ["ب"]) == 0.0
    assert jaccard([], []) == 0.0


# ---------------- parser ----------------

def test_extract_quoted_guillemets_and_straight():
    hits = extract_quoted('شغل «موزامارت» ثم "deep focus"')
    assert [h.text for h in hits] == ["موزامارت", "deep focus"]
    assert hits[0].start < hits[1].start


def test_extract_first_number_digits_and_words():
    assert extract_first_number("بعد 10 دقايق") == 10
    assert extract_first_number("بعد عشر دقايق") == 10
    assert extract_first_number("مفيش رقم") is None


def test_extract_times_with_meridiem():
    hits = extract_times("فاقني الساعة 6:30 ص وخليني نام تاني 7:45 م")
    assert len(hits) == 2
    assert hits[0].to_24h() == (6, 30)
    assert hits[1].to_24h() == (19, 45)


def test_extract_time_24h_untouched():
    hits = extract_times("الاجتماع 14:00")
    assert hits and hits[0].to_24h() == (14, 0)


def test_extract_command_basic_verbs():
    hit = extract_command("شغل الموسيقى الصوت هادي")
    assert isinstance(hit, CommandHit)
    assert hit.verb in {"شغل", "شغّل"}
    assert hit.argument.startswith("الموسيقى")


def test_extract_command_returns_none_when_absent():
    assert extract_command("ازيك عامل ايه النهارده") is None
    assert extract_command("") is None


def test_yes_no_short_replies_only():
    assert yes_no("ايوه") is True
    assert yes_no("لا") is False
    assert yes_no("مش عايز") is False
    assert yes_no("خلاص مش هعملها خالص نهائيا") is None  # too long to trust
    assert yes_no("") is None
