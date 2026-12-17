"""اختبارات luna_diacritics — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_diacritics import (
    MARKS,
    add_sukun_to_consonant_end,
    count_marks,
    fully_diacritized_ratio,
    has_diacritics,
    letters_only,
    mark_counts,
    per_letter,
    strip_all,
    strip_except_shadda,
    strip_marks,
)


def test_has_diacritics():
    assert has_diacritics("مُحَمَّد") is True
    assert has_diacritics("محمد") is False
    assert has_diacritics("") is False


def test_count_marks():
    assert count_marks("مُحَمَّد") == 5
    assert count_marks("عادي") == 0


def test_strip_all():
    assert strip_all("مُحَمَّد") == "محمد"
    assert strip_all("كِتَابٌ") == "كتاب"


def test_strip_except_shadda():
    out = strip_except_shadda("مُحَمَّد")
    assert "ّ" in out
    assert "\u064F" not in out
    assert "\u064E" not in out


def test_strip_marks_specific():
    out = strip_marks(["fatha"], "مَكَتب")
    assert "\u064E" not in out
    assert out == "مكتب"


def test_strip_marks_unknown_raises():
    try:
        strip_marks(["bogus"], "نص")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_mark_counts():
    counts = mark_counts("مُحَمَّد")
    assert counts.get("damma") == 1
    assert counts.get("fatha") == 2
    assert counts.get("shadda") == 1
    assert counts.get("kasra", 0) == 0


def test_per_letter_structure():
    pairs = per_letter("مُح")
    assert pairs[0][0] == "م"
    assert len(pairs[0][1]) == 1
    assert pairs[1][0] == "ح"
    assert pairs[1][1] == []


def test_letters_only():
    assert letters_only("مُحَمَّد") == ["م", "ح", "م", "د"]


def test_fully_diacritized_ratio():
    assert fully_diacritized_ratio("مُحَمَّد") == 1.0
    assert fully_diacritized_ratio("محمد") == 0.0
    assert fully_diacritized_ratio("") == 0.0


def test_add_sukun_to_consonant_end():
    out = add_sukun_to_consonant_end("محمد")
    assert out.endswith("د\u0652")
    marked = add_sukun_to_consonant_end("مُحمد")
    assert marked.endswith("د\u0652")


def test_marks_table():
    assert len(MARKS) == 8
    assert set(MARKS) == {"fatha", "damma", "kasra", "sukun", "shadda",
                          "tanween_fath", "tanween_damm", "tanween_kasr"}
