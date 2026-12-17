# -*- coding: utf-8 -*-
"""اختبارات نافذة الصيانة (pytest)."""

import pytest

from modules.core.loky_link_maintenance import MaintenanceScheduler, MaintenanceWindow


def test_in_window_basic():
    s = MaintenanceScheduler([MaintenanceWindow(weekday=2, start_minute=120, duration_minutes=60)])
    assert s.in_window(2 * 1440 + 120) is not None   # الثلاثاء 02:00
    assert s.in_window(2 * 1440 + 179) is not None
    assert s.in_window(2 * 1440 + 180) is None       # انتهت
    assert s.in_window(0 * 1440 + 120) is None       # يوم آخر


def test_defer_rules():
    s = MaintenanceScheduler([MaintenanceWindow(2, 120, 60)])
    assert s.defer_task(2 * 1440 + 130, urgent=False) == (True, "داخل نافذة الصيانة")
    assert s.defer_task(2 * 1440 + 130, urgent=True)[1] == "مهمة ملحّة تتجاوز الصيانة"
    assert s.defer_task(5 * 1440 + 130, urgent=False) == (False, "خارج نافذة الصيانة")


def test_minutes_until():
    s = MaintenanceScheduler([MaintenanceWindow(2, 120, 60)])
    # الاثنين 00:00 → الثلاثاء 02:00 = 1560 دقيقة
    assert s.minutes_until_window(0) == 1560
    # بعد النافذة بيوم: المسافة للحلقة القادمة
    assert s.minutes_until_window(3 * 1440) == (2 * 1440 + 120 - 3 * 1440) % (7 * 1440)


def test_no_windows():
    s = MaintenanceScheduler()
    assert s.in_window(100) is None
    assert s.minutes_until_window(100) is None
    assert s.defer_task(100, False) == (False, "خارج نافذة الصيانة")


def test_validation():
    with pytest.raises(ValueError):
        MaintenanceWindow(7, 0, 30).validate()
    with pytest.raises(ValueError):
        MaintenanceWindow(0, 1440, 30).validate()
    with pytest.raises(ValueError):
        MaintenanceWindow(0, 0, 0).validate()
    with pytest.raises(ValueError):
        MaintenanceWindow(0, 0, 721).validate()
    with pytest.raises(ValueError):
        MaintenanceScheduler([MaintenanceWindow(0, 0, 30)] * 4)


def test_multiple_windows():
    s = MaintenanceScheduler([
        MaintenanceWindow(0, 60, 30),
        MaintenanceWindow(4, 600, 120),
    ])
    assert s.windows_count() == 2
    assert s.in_window(0 * 1440 + 70) is not None
    assert s.in_window(4 * 1440 + 700) is not None
    assert s.minutes_until_window(4 * 1440 + 500) == 100
