# -*- coding: utf-8 -*-
"""اختبارات المراقب: قرارات مغلقة، عتبات، صمت كتابة، مجلد غائب.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_watchdog.py -q
"""

import os
import tempfile
import time
import unittest

from modules.core.loky_link_watchdog import (
    CompanionWatchdog, FAIL_FILE_BYTES, WARN_FILE_BYTES, STALE_WRITE_SECONDS,
    build_watchdog,
)

NOW = 1_700_000_000


class WD(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.link = os.path.join(self.tmp.name, "link")
        os.makedirs(self.link)
        self.wd = CompanionWatchdog(self.link, now=lambda: NOW)

    def tearDown(self):
        self.tmp.cleanup()

    def mk(self, name, size=10, mtime=None):
        path = os.path.join(self.link, name)
        with open(path, "wb") as fh:
            fh.write(b"x" * size)
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path


class TestBasics(WD):
    def test_empty_dir_ok(self):
        r = self.wd.check()
        self.assertTrue(r["ok"])
        self.assertEqual(r["overall"], "ok")
        self.assertEqual(r["notes"], [])

    def test_missing_dir_warns(self):
        wd = CompanionWatchdog(os.path.join(self.tmp.name, "لا-يوجد"), now=lambda: NOW)
        r = wd.check()
        self.assertEqual(r["overall"], "warn")
        self.assertIn("غير موجود", r["notes"][0]["message"])

    def test_human_summary_ok(self):
        self.assertIn("سليمة", self.wd.human_summary())

    def test_summary_shape(self):
        r = self.wd.check()
        self.assertIn("checked_at", r)
        self.assertIn("level", r)
        self.assertIn("notes", r)


class TestFileSizes(WD):
    def test_big_file_warns(self):
        self.mk("huge.jsonl", size=WARN_FILE_BYTES)
        r = self.wd.check()
        self.assertEqual(r["overall"], "warn")
        self.assertTrue(any("كبير" in n["message"] for n in r["notes"]))

    def test_huge_file_fails(self):
        # نكتب ملفًا نادرًا كبيرًا؟ 500MB غير عملي بالاختبار — حقن: نستخدم sparse.
        path = self.mk("massive.jsonl", size=1024)
        with open(path, "r+b") as fh:
            fh.truncate(FAIL_FILE_BYTES)  # ملف متفرق — حجم منطقي 500MB
        r = self.wd.check()
        self.assertEqual(r["overall"], "fail")
        self.assertFalse(r["ok"])
        self.assertTrue(any("ضخم" in n["message"] for n in r["notes"]))

    def test_small_file_silent(self):
        self.mk("normal.jsonl", size=1024)
        r = self.wd.check()
        self.assertEqual(r["overall"], "ok")

    def test_boundary_warn_exact(self):
        self.mk("b.jsonl", size=WARN_FILE_BYTES)
        r = self.wd.check()
        self.assertEqual(r["overall"], "warn")


class TestWriteSilence(WD):
    def test_recent_write_ok(self):
        self.mk("a.jsonl", mtime=NOW - 60)
        r = self.wd.check()
        self.assertEqual(r["overall"], "ok")

    def test_day_silence_warns(self):
        self.mk("a.jsonl", mtime=NOW - STALE_WRITE_SECONDS - 100)
        r = self.wd.check()
        self.assertEqual(r["overall"], "warn")
        self.assertTrue(any("يوم" in n["message"] for n in r["notes"]))

    def test_week_silence_fails(self):
        self.mk("a.jsonl", mtime=NOW - STALE_WRITE_SECONDS * 8)
        r = self.wd.check()
        self.assertEqual(r["overall"], "fail")
        self.assertTrue(any("أسبوع" in n["message"] for n in r["notes"]))

    def test_fresh_beats_old(self):
        """أحدث ملف حديث يمنع إنذار الصمت رغم وجود قديم."""
        self.mk("old.jsonl", mtime=NOW - STALE_WRITE_SECONDS * 10)
        self.mk("new.jsonl", mtime=NOW - 30)
        r = self.wd.check()
        self.assertEqual(r["overall"], "ok")


class TestAggregation(WD):
    def test_fail_wins_over_warn(self):
        path = self.mk("massive.jsonl", size=1024)
        with open(path, "r+b") as fh:
            fh.truncate(FAIL_FILE_BYTES)
        self.mk("big.jsonl", size=WARN_FILE_BYTES)
        r = self.wd.check()
        self.assertEqual(r["overall"], "fail")

    def test_notes_carry_components(self):
        self.mk("big.jsonl", size=WARN_FILE_BYTES)
        r = self.wd.check()
        self.assertEqual(r["notes"][0]["component"], "big.jsonl")

    def test_summary_warn_and_fail(self):
        self.mk("big.jsonl", size=WARN_FILE_BYTES)
        self.assertIn("تنبيهات", self.wd.human_summary())
        path = self.mk("massive.jsonl", size=1024)
        with open(path, "r+b") as fh:
            fh.truncate(FAIL_FILE_BYTES)
        self.assertIn("مشاكل", self.wd.human_summary())

    def test_build_watchdog_path(self):
        wd = build_watchdog(self.tmp.name, now=lambda: NOW)
        self.assertEqual(wd.link_dir, os.path.join(self.tmp.name, "data", "link"))


if __name__ == "__main__":
    unittest.main()
