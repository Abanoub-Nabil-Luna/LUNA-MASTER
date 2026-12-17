"""اختبارات luna_text_truncate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_text_truncate import (
        fits,
        hard_clip,
        overflow_amount,
        truncate_chars,
        truncate_middle,
        truncate_sentences,
        truncate_words,
)


def test_truncate_chars():
        assert truncate_chars("abcdefgh", 6) == "abcde…"
        assert truncate_chars("abc", 6) == "abc"


def test_truncate_chars_bad():
        try:
                truncate_chars("abc", 0)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_truncate_words():
        assert truncate_words("a b c d", 2) == "a b…"
        assert truncate_words("a b", 5) == "a b"


def test_truncate_sentences():
        out = truncate_sentences("اول. ثانٍ. ثالث.", 2)
        assert out.startswith("اول. ثانٍ.")
        assert out.endswith("…")


def test_truncate_middle():
        assert truncate_middle("abcdefgh", 6) == "abc…gh"
        assert truncate_middle("abc", 6) == "abc"


def test_hard_clip():
        assert hard_clip("abcdef", 3) == "abc"


def test_fits():
        assert fits("abc", 3) is True
        assert fits("abcd", 3) is False


def test_overflow_amount():
        assert overflow_amount("abcde", 3) == 2
        assert overflow_amount("ab", 5) == 0
