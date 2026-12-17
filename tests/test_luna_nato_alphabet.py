"""اختبارات luna_nato_alphabet — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_nato_alphabet import (
        from_nato_spelling,
        from_nato_word,
        nato_map,
        spell_join,
        spell_nato,
)


def test_spell_basic():
        assert spell_nato("AB") == ["Alfa", "Bravo"]


def test_spell_digits_and_space():
        assert spell_nato("1 2") == ["One", "(space)", "Two"]


def test_spell_lowercase():
        assert spell_nato("k") == ["Kilo"]


def test_spell_join():
        assert spell_join("OK") == "Oscar - Kilo"


def test_from_nato_word():
        assert from_nato_word("Alfa") == "A"
        assert from_nato_word("nine") == "9"


def test_from_nato_unknown():
        try:
                from_nato_word("Unknown")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_roundtrip():
        original = "AB 1"
        assert from_nato_spelling(spell_nato(original)) == original


def test_nato_map_size():
        assert len(nato_map()) == 36
