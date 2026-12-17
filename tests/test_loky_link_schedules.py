# -*- coding: utf-8 -*-
"""اختبارات الجداول: نوافذ عابرة لمنتصف الليل، أيام، انتظار، سجل.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_schedules.py -q
"""

import time
import unittest

from modules.core.loky_link_schedules import (
    ScheduleRegistry, ScheduleWindow, default_registry, _hm_to_minutes,
)


class TestWindow(unittest.TestCase):
    def test_simple_day_window(self):
        w = ScheduleWindow("work", _hm_to_minutes(9), _hm_to_minutes(17))
        self.assertTrue(w.contains(9 * 60, 0))
        self.assertTrue(w.contains(16 * 60 + 59, 3))
        self.assertFalse(w.contains(17 * 60, 0))
        self.assertFalse(w.contains(8 * 60, 0))
        self.assertFalse(w.crosses_midnight())

    def test_midnight_crossing(self):
        w = ScheduleWindow("night", _hm_to_minutes(23), _hm_to_minutes(7))
        self.assertTrue(w.crosses_midnight())
        self.assertTrue(w.contains(23 * 60, 0))
        self.assertTrue(w.contains(3 * 60, 0))
        self.assertTrue(w.contains(6 * 60 + 59, 0))
        self.assertFalse(w.contains(7 * 60, 0))
        self.assertFalse(w.contains(12 * 60, 0))

    def test_day_filter(self):
        w = ScheduleWindow("weekend", 0, 1439, days=[5, 6])
        self.assertTrue(w.contains(100, 5))
        self.assertFalse(w.contains(100, 0))
        self.assertEqual([5, 6], w.days)

    def test_days_dedup_sorted(self):
        w = ScheduleWindow("x", 0, 60, days=[6, 2, 6, 0])
        self.assertEqual([0, 2, 6], w.days)

    def test_minutes_until_open_forward(self):
        w = ScheduleWindow("work", 9 * 60, 17 * 60)
        self.assertEqual(60, w.minutes_until_open(8 * 60))
        self.assertEqual(0, w.minutes_until_open(10 * 60))

    def test_minutes_until_open_wrap(self):
        w = ScheduleWindow("night", 23 * 60, 7 * 60)
        self.assertEqual(60, w.minutes_until_open(22 * 60))
        # بعد منتصف الليل داخل النافذة => صفر.
        self.assertEqual(0, w.minutes_until_open(1 * 60))

    def test_invalid_names(self):
        for bad in ("", "مسافة فاصلة", "has space", "dash-dash"):
            with self.assertRaises(ValueError):
                ScheduleWindow(bad, 0, 60)

    def test_invalid_minutes(self):
        with self.assertRaises(ValueError):
            ScheduleWindow("x", -1, 60)
        with self.assertRaises(ValueError):
            ScheduleWindow("x", 0, 1440)
        with self.assertRaises(ValueError):
            ScheduleWindow("x", 60, 60)

    def test_invalid_days(self):
        with self.assertRaises(ValueError):
            ScheduleWindow("x", 0, 60, days=[])
        with self.assertRaises(ValueError):
            ScheduleWindow("x", 0, 60, days=[7])

    def test_describe(self):
        w = ScheduleWindow("nightly_backup", 120, 300)
        s = w.describe()
        self.assertIn("nightly_backup", s)
        self.assertIn("02:00", s)
        self.assertIn("05:00", s)
        self.assertIn("كل الأيام")


class TestRegistry(unittest.TestCase):
    def test_upsert_get_remove(self):
        reg = ScheduleRegistry()
        w = ScheduleWindow("a", 0, 60)
        reg.upsert(w)
        self.assertEqual(w, reg.get("a"))
        self.assertTrue(reg.remove("a"))
        self.assertFalse(reg.remove("a"))
        self.assertIsNone(reg.get("a"))

    def test_names_sorted(self):
        reg = ScheduleRegistry()
        reg.upsert(ScheduleWindow("z", 0, 1))
        reg.upsert(ScheduleWindow("a", 0, 1))
        self.assertEqual(["a", "z"], reg.names())

    def test_evaluate_unknown(self):
        reg = ScheduleRegistry()
        r = reg.evaluate("ghost")
        self.assertFalse(r["ok"])
        self.assertIn("غير معروفة", r["error"])

    def _ts(self, hour, minute, weekday=0):
        """يبني طابعًا زمنيًا يحاكي ساعة محلية عبر struct_time مباشرة."""
        import time as t
        # نبني طابعًا من اليوم الحالي بساعة/دقيقة محلية محددة.
        now = t.time()
        lt = t.localtime(now)
        import calendar
        ts = calendar.timegm((lt.tm_year, lt.tm_mon, lt.tm_mday, hour, minute, 0, 0, 0, 0))
        return ts - t.timezone  # تحويل إلى زمن محلي مكافئ

    def test_evaluate_inside_and_outside(self):
        reg = ScheduleRegistry()
        reg.upsert(ScheduleWindow("work", 9 * 60, 17 * 60))
        inside = reg.evaluate("work", at_ts=self._ts(10, 0))
        self.assertTrue(inside["ok"])
        self.assertTrue(inside["inside"])
        self.assertIsNone(inside["minutes_until_open"])
        outside = reg.evaluate("work", at_ts=self._ts(20, 0))
        self.assertFalse(outside["inside"])
        self.assertTrue(outside["minutes_until_open"] > 0)

    def test_describe_all(self):
        reg = default_registry()
        d = reg.describe_all()
        self.assertEqual(2, len(d))
        self.assertTrue(any("nightly_backup" in x for x in d))
        self.assertTrue(any("notifications_rest" in x for x in d))

    def test_defaults_shape(self):
        reg = default_registry()
        self.assertEqual({"nightly_backup", "notifications_rest"}, set(reg.names()))


if __name__ == "__main__":
    unittest.main()
