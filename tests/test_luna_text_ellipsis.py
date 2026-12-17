"""اختبارات luna_text_ellipsis — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_text_ellipsis import (
        dot_leader,
        ellipsis_end,
        ellipsis_middle,
        ellipsis_start,
        ellipsis_words,
        needs_ellipsis,
)


def test_ellipsis_end():
        assert ellipsis_end("abcdef", 5) == "abcd…"
        assert ellipsis_end("abc", 5) == "abc"
        assert ellipsis_end("abcdef", 2, suffix="") == "ab"


def test_ellipsis_start():
        assert ellipsis_start("abcdef", 5) == "…cdef"
        assert ellipsis_start("abc", 5) == "abc"


def test_ellipsis_middle():
        assert ellipsis_middle("abcdefgh", 6) == "abc…gh"
        assert ellipsis_middle("abc", 6) == "abc"


def test_ellipsis_words():
        assert ellipsis_words("a b c d", 2) == "a b…"
        assert ellipsis_words("a b", 5) == "a b"


def test_ellipsis_bad():
        try:
                ellipsis_end("abc", 0)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_dot_leader():
        assert dot_leader("الفصل", 8) == "الفصل..."
        assert dot_leader("طويل جدًا هنا", 5) == "طويل "


def test_needs_ellipsis():
        assert needs_ellipsis("abcdef", 5) is True
        assert needs_ellipsis("abc", 5) is False
