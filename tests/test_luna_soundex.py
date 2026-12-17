"""اختبارات luna_soundex — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_soundex import (
    arabic_soundex,
    arabic_sounds_like,
    group_by_soundex,
    phonetic_candidates,
    soundex,
    sounds_like,
)


def test_classic_vectors():
    assert soundex("Robert") == "R163"
    assert soundex("Rupert") == "R163"
    assert soundex("Ashcraft") == "A261"
    assert soundex("Tymczak") == "T522"
    assert soundex("Pfister") == "P236"


def test_honeyman():
    assert soundex("Honeyman") == "H555"


def test_empty_and_nonalpha():
    assert soundex("") == ""
    assert soundex("123") == ""


def test_length_parameter():
    assert len(soundex("Robert", length=6)) == 6
    assert soundex("Robert", length=2) == "R1"


def test_sounds_like():
    assert sounds_like("Robert", "Rupert") is True
    assert sounds_like("Robert", "Radcliff") is False


def test_vowels_separate_codes():
    assert soundex("Jackson") == "J250"


def test_arabic_soundex_shape():
    code = arabic_soundex("محمد")
    assert code[0] == "م"
    assert len(code) >= 2


def test_arabic_sounds_like_similar():
    assert arabic_sounds_like("احمد", "أحمد") is True


def test_arabic_sounds_like_different():
    assert arabic_sounds_like("كتاب", "قمر") is False


def test_arabic_empty():
    assert arabic_soundex("") == ""


def test_group_by_soundex():
    groups = group_by_soundex(["Robert", "Rupert", "Smith"])
    keys = set(groups)
    assert any(len(groups[k]) == 2 for k in keys)


def test_phonetic_candidates():
    names = ["Robert", "Rupert", "Sara"]
    cands = phonetic_candidates("Robert", names)
    assert "Robert" in cands
    assert "Rupert" in cands
    assert "Sara" not in cands
