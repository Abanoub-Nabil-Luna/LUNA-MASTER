"""اختبارات luna_split_sentences — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_split_sentences import (
        average_sentence_length,
        first_sentence,
        last_sentence,
        longest_sentence,
        sentence_count,
        sentences_with,
        split_sentences,
)


def test_split_basic():
        assert split_sentences("أول. ثانٍ. ثالث.") == ["أول.", "ثانٍ.", "ثالث."]


def test_split_without_terminal():
        assert split_sentences("أول. ثانٍ.", keep_terminal=False) == ["أول", "ثانٍ"]


def test_split_arabic_question():
        out = split_sentences("كيف الحال؟ بخير.")
        assert len(out) == 2
        assert out[0].endswith("؟")


def test_split_tail_no_terminal():
        assert split_sentences("أول. نهاية") == ["أول.", "نهاية"]


def test_sentence_count():
        assert sentence_count("واحد! اثنان؟ ثلاثة.") == 3
        assert sentence_count("") == 0


def test_first_last():
        text = "البداية هنا. الوسط. النهاية هنا."
        assert first_sentence(text) == "البداية هنا."
        assert last_sentence(text) == "النهاية هنا."


def test_average_length():
        assert average_sentence_length("a b c. d e.") == 2.5
        assert average_sentence_length("") == 0.0


def test_longest_sentence():
        text = "قصيرة. هذه الجملة الأطول من غيرها. متوسطة."
        assert longest_sentence(text).startswith("هذه")


def test_sentences_with():
        text = "في البيت قطة. في الشارع كلب. قطة صغيرة."
        out = sentences_with(text, "قطة")
        assert len(out) == 2
