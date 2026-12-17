"""اختبارات luna_zodiac_sign — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_zodiac_sign import (
    element_of,
    ruling_planet,
    zodiac_date_range,
    zodiac_sign,
)


def test_zodiac_basics():
    assert zodiac_sign(3, 25) == "الحمل"
    assert zodiac_sign(8, 1) == "الأسد"
    assert zodiac_sign(12, 25) == "الجدي"


def test_zodiac_boundaries():
    assert zodiac_sign(1, 19) == "الجدي"
    assert zodiac_sign(1, 20) == "الدلو"
    assert zodiac_sign(6, 21) == "السرطان"
    assert zodiac_sign(6, 20) == "الجوزاء"


def test_zodiac_bad_month():
    try:
        zodiac_sign(13, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_zodiac_bad_day():
    try:
        zodiac_sign(5, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_elements():
    assert element_of("الأسد") == "نار"
    assert element_of("العذراء") == "تراب"
    assert element_of("الدلو") == "هواء"
    assert element_of("الحوت") == "ماء"


def test_element_bad():
    try:
        element_of("غير موجود")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ruling_planet():
    assert ruling_planet("الأسد") == "الشمس"
    assert ruling_planet("السرطان") == "القمر"


def test_date_range():
    assert zodiac_date_range("الحمل") == "21/3 - 20/4"
    assert zodiac_date_range("الجدي") == "23/12 - 20/1"
