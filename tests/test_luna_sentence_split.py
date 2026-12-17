"""اختبارات فاصل الجمل: اختصارات، نهايات متتالية، وإحصاءات."""

import pytest

from modules.core.luna_sentence_split import (
    SentenceError,
    longest_sentence_index,
    sentence_lengths,
    split_sentences,
)


# -- التقسيم ------------------------------------------------------------------

def test_basic_split_arabic_terminators():
    result = split_sentences("السلام عليكم. كيف حالك؟ بخير!")
    assert result.sentences == ("السلام عليكم.", "كيف حالك؟", "بخير!")
    assert result.terminators_used == 3


def test_abbreviations_not_split():
    result = split_sentences("زرت د. أحمد أمس. ثم غادرت.")
    assert result.sentences == ("زرت د. أحمد أمس.", "ثم غادرت.")
    # اختصار في نهاية النص: بلا جملة تالية تُضاف.
    ending = split_sentences("انتظر د.")
    assert ending.sentences == ("انتظر د.",)


def test_consecutive_terminators_counted_once_for_split():
    result = split_sentences("مذهل!! أحقًا؟؟ نعم.")
    assert result.sentences == ("مذهل!", "أحقًا؟", "نعم.")
    assert result.terminators_used == 5   # كل النهايات عدّت، القص مرتين فقط


def test_ellipsis_is_terminator():
    result = split_sentences("انتظر… ثم انطلق")
    assert result.sentences == ("انتظر…", "ثم انطلق")


def test_whitespace_collapsed_and_empty_skipped():
    result = split_sentences("جملة   متباعدة.    \n أخرى.")
    assert result.sentences == ("جملة متباعدة.", "أخرى.")


def test_no_terminator_returns_whole_text():
    result = split_sentences("نص بلا نهاية")
    assert result.sentences == ("نص بلا نهاية",)
    assert result.terminators_used == 0


def test_split_validation_codes():
    with pytest.raises(SentenceError) as wrong_type:
        split_sentences(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"
    with pytest.raises(SentenceError) as too_long:
        split_sentences("س" * 100_001)
    assert too_long.value.code == "text_too_long"


# -- الإحصاءات ----------------------------------------------------------------

def test_sentence_lengths_and_longest():
    sentences = ("واحد اثنان ثلاثة.", "كلمة.", "خمسة كلمات هنا تمامًا الآن.")
    assert sentence_lengths(sentences) == (3, 1, 5)
    assert longest_sentence_index(sentences) == 2
    assert longest_sentence_index(()) is None
    # التعادل: أول ظهور يفوز.
    tie = ("اثنان كلمتان.", "كلمتان أيضا.")
    assert longest_sentence_index(tie) == 0


def test_lengths_validation():
    with pytest.raises(SentenceError) as wrong_type:
        sentence_lengths("نص")  # type: ignore[arg-type]
    assert wrong_type.value.code == "sentences_invalid"
