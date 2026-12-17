"""اختبارات luna_pluralize_ar — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pluralize_ar import (
    attached_pronoun,
    count_phrase,
    gender_of,
    pluralize,
    singular_from_dual,
    to_arabic_digits,
)


def test_to_arabic_digits():
    assert to_arabic_digits(123) == "١٢٣"
    assert to_arabic_digits(0) == "٠"


def test_pluralize_irregular():
    assert pluralize("رجل") == "رجال"
    assert pluralize("كتاب") == "كتب"
    assert pluralize("عين") == "عيون"


def test_pluralize_ta_marbuta():
    assert pluralize("سيارة") == "سيارات"
    assert pluralize("مدينة") == "مدن"


def test_pluralize_default_waw_nun():
    assert pluralize("مهندس") == "مهندسون"


def test_pluralize_empty():
    try:
        pluralize("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_singular_from_dual():
    assert singular_from_dual("مهندسان") == "مهندس"
    assert singular_from_dual("معلّمين") == "معلّم"


def test_singular_from_dual_invalid():
    try:
        singular_from_dual("كتاب")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_count_phrase_small():
    out = count_phrase(3, "كتاب")
    assert "٣" in out


def test_count_phrase_one_two():
    assert count_phrase(1, "رجل").endswith("رجل")
    out = count_phrase(2, "رجل")
    assert "ان" in out or out.endswith("ين")


def test_count_phrase_zero():
    assert "لا" in count_phrase(0, "كتاب")


def test_count_phrase_negative():
    try:
        count_phrase(-1, "كتاب")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_gender_of():
    assert gender_of("سيارة") == "feminine"
    assert gender_of("قلم") == "masculine"
    assert gender_of("مصطفى") == "feminine"


def test_attached_pronoun():
    assert attached_pronoun("كتاب", "ه") == "كتابه"
    assert attached_pronoun("سيارة", "ها") == "سيارةها"


def test_attached_pronoun_invalid():
    try:
        attached_pronoun("كتاب", "x")
        assert False, "expected ValueError"
    except ValueError:
        pass
