"""اختبارات luna_ordinal_suffix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ordinal_suffix import (
    arabic_ordinal_feminine,
    arabic_ordinal_masculine,
    english_ordinal,
    podium_label,
    position_label,
    rank_changes,
)


def test_english_ordinal_basic():
    assert english_ordinal(1) == "1st"
    assert english_ordinal(2) == "2nd"
    assert english_ordinal(3) == "3rd"
    assert english_ordinal(4) == "4th"


def test_english_ordinal_teens():
    assert english_ordinal(11) == "11th"
    assert english_ordinal(12) == "12th"
    assert english_ordinal(13) == "13th"
    assert english_ordinal(21) == "21st"
    assert english_ordinal(111) == "111th"


def test_english_ordinal_negative():
    try:
        english_ordinal(-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_arabic_masculine():
    assert arabic_ordinal_masculine(1) == "الأول"
    assert arabic_ordinal_masculine(10) == "العاشر"


def test_arabic_feminine():
    assert arabic_ordinal_feminine(1) == "الأولى"
    assert arabic_ordinal_feminine(3) == "الثالثة"


def test_arabic_unsupported():
    try:
        arabic_ordinal_masculine(11)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_position_label():
    assert position_label(3) == "3"
    assert position_label(3, 10) == "3/10"


def test_position_label_bad():
    try:
        position_label(5, 3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rank_changes():
    assert rank_changes(5, 3) == "up"
    assert rank_changes(2, 7) == "down"
    assert rank_changes(4, 4) == "same"


def test_podium():
    assert podium_label(1) == "ذهبية"
    assert podium_label(3) == "برونزية"
    assert podium_label(9) == "لا مركز"
