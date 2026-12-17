# -*- coding: utf-8 -*-
"""اختبارات التنسيق المحلي — pytest محلي خالص."""

from modules.core.loky_link_locale_format import (
    group_thousands,
    humanize_bytes,
    humanize_duration,
    relative_time,
)


def test_group_thousands():
    assert group_thousands(1234567) == "1,234,567"
    assert group_thousands(999) == "999"
    assert group_thousands(1000) == "1,000"
    assert group_thousands(-9876543) == "-9,876,543"
    assert group_thousands(0) == "0"
    assert group_thousands("abc") == ""


def test_humanize_duration():
    assert humanize_duration(45) == "45 ثانية"
    assert humanize_duration(60) == "1 دقيقة"
    assert humanize_duration(125) == "2 دقيقة و5 ثانية"
    assert humanize_duration(3600) == "1 ساعة"
    assert humanize_duration(3900) == "1 ساعة و5 دقيقة"
    assert humanize_duration(90000) == "1 يوم و1 ساعة"
    assert humanize_duration(-5) == "مدة غير صالحة"
    assert humanize_duration("x") == "مدة غير صالحة"


def test_humanize_bytes():
    assert humanize_bytes(512) == "512 بايت"
    assert humanize_bytes(2048) == "2.0 كيلوبايت"
    assert humanize_bytes(5 * 1024 * 1024) == "5.0 ميغابايت"
    assert humanize_bytes(2 * 1024 ** 3) == "2.0 غيغابايت"
    assert humanize_bytes(-1) == "حجم غير صالح"


def test_relative_time():
    now = 1_000_000
    assert relative_time(now, now) == "الآن"
    assert relative_time(now - 30, now) == "الآن"
    assert relative_time(now - 300, now) == "قبل 5 دقيقة"
    assert relative_time(now - 7200, now) == "قبل 2 ساعة"
    assert relative_time(now - 3 * 86_400, now) == "قبل 3 يوم"
    assert relative_time(now + 10, now) == "في المستقبل"
    assert relative_time("x", now) == "زمن غير صالح"
