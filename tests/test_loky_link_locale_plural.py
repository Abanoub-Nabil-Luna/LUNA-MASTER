# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لصيغ الجمع العربية."""
import pytest

from modules.core.loky_link_locale_plural import (
    DEFAULT_NOUNS, minutes_phrase, phrase, phrase_default, plural_category,
)


def test_categories():
    assert plural_category(0) == "zero"
    assert plural_category(1) == "one"
    assert plural_category(2) == "two"
    for n in (3, 5, 10):
        assert plural_category(n) == "few"
    for n in (11, 25, 99):
        assert plural_category(n) == "many"
    for n in (100, 101, 110, 1000):
        assert plural_category(n) == "other"
    assert plural_category(112) == "many"


def test_negative_rejected():
    with pytest.raises(ValueError):
        plural_category(-1)


def test_phrase_messages():
    assert phrase_default(0, "رسالة") == "لا رسائل"
    assert phrase_default(1, "رسالة") == "رسالة واحدة"
    assert phrase_default(2, "رسالة") == "رسالتان"
    assert phrase_default(5, "رسالة") == "5 رسائل"
    assert phrase_default(15, "رسالة") == "15 رسالة"


def test_phrase_attachments():
    assert phrase_default(0, "مرفق") == "لا مرفقات"
    assert phrase_default(2, "مرفق") == "مرفقان"
    assert phrase_default(7, "مرفق") == "7 مرفقات"
    assert phrase_default(30, "مرفق") == "30 مرفقًا"


def test_unknown_noun_raises():
    with pytest.raises(KeyError):
        phrase_default(3, "فوضى")


def test_minutes_phrase():
    assert minutes_phrase(1) == "منذ دقيقة واحدة"
    assert minutes_phrase(2) == "منذ دقيقتين"
    assert minutes_phrase(45) == "منذ 45 دقيقة"
    with pytest.raises(ValueError):
        minutes_phrase(-3)


def test_phrase_generic_tuple():
    forms = DEFAULT_NOUNS["محادثة"]
    assert phrase(9, "محادثة", forms) == "9 محادثات"
    assert phrase(1, "محادثة", forms) == "محادثة واحدة"
