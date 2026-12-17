# -*- coding: utf-8 -*-
"""اختبارات نوافذ الصيانة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_maintenance_window import MaintenanceWindows


def test_add_and_validation():
    mw = MaintenanceWindows()
    w = mw.add_window(2, 3 * 60, 120)  # الأربعاء 3 صباحًا لمدة ساعتين
    assert w == {"day": 2, "minute": 180, "duration": 120}
    with pytest.raises(ValueError):
        mw.add_window(7, 0, 60)
    with pytest.raises(ValueError):
        mw.add_window(0, 1440, 60)
    with pytest.raises(ValueError):
        mw.add_window(0, 0, 14)
    with pytest.raises(ValueError):
        mw.add_window(0, 0, 721)


def test_contains_simple_and_crossing():
    mw = MaintenanceWindows()
    mw.add_window(2, 23 * 60, 120)  # تعبر منتصف يوم الأربعاء
    assert mw.contains(2, 23 * 60 + 30)
    assert mw.contains(3, 0)          # بعد منتصف الليل
    assert mw.contains(3, 0 + 59)     # آخر دقيقة (120 دقيقة من 23:00)
    assert not mw.contains(3, 60)
    assert not mw.contains(1, 12 * 60)
    assert not mw.contains(9, 0)


def test_next_window_start():
    mw = MaintenanceWindows()
    assert mw.next_window_start(0, 0) is None
    mw.add_window(5, 600, 60)   # الجمعة 10:00
    mw.add_window(1, 120, 60)   # الثلاثاء 2:00
    nxt = mw.next_window_start(3, 0)  # الأربعاء فجرًا
    assert nxt["day"] == 5
    nxt2 = mw.next_window_start(6, 0)  # السبت: الأقرب الثلاثاء القادم
    assert nxt2["day"] == 1


def test_independence():
    mw = MaintenanceWindows()
    mw.add_window(0, 0, 60)
    w1 = mw.windows()[0]
    w1["duration"] = 999  # تعديل النسخة لا يمس الأصل
    assert mw.windows()[0]["duration"] == 60
