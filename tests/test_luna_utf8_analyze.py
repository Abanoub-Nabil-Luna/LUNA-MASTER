"""اختبارات luna_utf8_analyze — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_utf8_analyze import (
    analyze,
    bidi_safe_wrap,
    byte_length,
    char_classes,
    has_rtl,
    is_rtl_dominant,
    longest_word,
    strip_diacritics_count,
    truncate_bytes,
)


def test_analyze_empty():
    stats = analyze("")
    assert stats["chars"] == 0
    assert stats["rtl_ratio"] == 0.0


def test_analyze_arabic():
    stats = analyze("مرحبا بالعالم 123")
    assert stats["arabic"] == 13
    assert stats["digits"] == 3
    assert stats["words"] == 3
    assert stats["rtl_ratio"] == 1.0


def test_analyze_mixed():
    stats = analyze("Hello مرحبا")
    assert stats["latin"] == 5
    assert stats["arabic"] == 5
    assert stats["rtl_ratio"] == 0.5


def test_analyze_bytes():
    stats = analyze("أ")  # محرفان بايتات؟ لا: أ = 2 بايتات
    assert stats["bytes"] == 2


def test_analyze_lines():
    assert analyze("a\nb\nc")["lines"] == 3


def test_byte_length():
    assert byte_length("abc") == 3
    assert byte_length("أ") == 2


def test_char_classes():
    got = char_classes("a1 ب ")
    assert got == ["latin", "digit", "space", "arabic", "space"]


def test_has_rtl():
    assert has_rtl("مرحبا") is True
    assert has_rtl("hello") is False
    assert has_rtl("") is False


def test_is_rtl_dominant():
    assert is_rtl_dominant("مرحبا") is True
    assert is_rtl_dominant("hello") is False
    assert is_rtl_dominant("Hello مرحبا") is False


def test_bidi_safe_wrap():
    wrapped = bidi_safe_wrap("عربي")
    assert wrapped.startswith("\u202B")
    assert wrapped.endswith("\u202C")
    assert bidi_safe_wrap("latin") == "latin"


def test_strip_diacritics_count():
    stripped, removed = strip_diacritics_count("مُحَمَّد")
    assert stripped == "محمد"
    assert removed == 4


def test_longest_word():
    assert longest_word("مرحبا بالعالم الجميل") == "بالعالم"
    assert longest_word("") == ""


def test_truncate_bytes():
    text = "أأأ"  # 6 بايتات
    assert truncate_bytes(text, 4) == "أأ"
    assert truncate_bytes(text, 100) == text
    assert truncate_bytes(text, 0) == ""


def test_truncate_bytes_negative():
    try:
        truncate_bytes("x", -1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_truncate_no_corruption():
    for limit in range(1, 12):
        out = truncate_bytes("مرحبا بالعالم", limit)
        assert (out.encode("utf-8"))[:limit] == ("مرحبا بالعالم".encode("utf-8"))[:limit]
