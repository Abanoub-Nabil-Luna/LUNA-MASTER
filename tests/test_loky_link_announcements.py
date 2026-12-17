# -*- coding: utf-8 -*-
"""اختبارات الإعلانات: حدود النص، الأقدمية، التنظيف المدمج، الذرية.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_announcements.py -q
"""

import json
import os
import tempfile
import unittest

from modules.core.loky_link_announcements import (
    CompanionAnnouncements, MAX_ACTIVE, MAX_ANNOUNCEMENT_CHARS,
    LIFETIME_SECONDS, default_announcements_path,
)


class Ann(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "ann.jsonl")
        self.a = CompanionAnnouncements(self.path, now=lambda: 1_700_000_000)

    def tearDown(self):
        self.tmp.cleanup()


class TestPublish(Ann):
    def test_publish_ok(self):
        r = self.a.publish("سنعيد تشغيل الخادم الساعة 10")
        self.assertTrue(r["ok"])
        self.assertTrue(r["id"])
        self.assertEqual(1, len(self.a.active()))

    def test_text_flattened(self):
        r = self.a.publish("سطر1\nسطر2  مع  مسافات")
        self.assertEqual("سطر1 سطر2 مع مسافات", r["text"])

    def test_empty_rejected(self):
        self.assertFalse(self.a.publish("")["ok"])
        self.assertFalse(self.a.publish("   ")["ok"])
        self.assertFalse(self.a.publish(None)["ok"])

    def test_over_limit_rejected(self):
        r = self.a.publish("ط" * (MAX_ANNOTATION := MAX_ANNOUNCEMENT_CHARS + 1))
        self.assertFalse(r["ok"])
        self.assertIn(str(MAX_ANNOUNCEMENT_CHARS), r["error"])

    def test_exact_limit_ok(self):
        r = self.a.publish("ط" * MAX_ANNOUNCEMENT_CHARS)
        self.assertTrue(r["ok"])

    def test_author_sanitized(self):
        r = self.a.publish("نص", author="  المالك\nالأول  ")
        listed = self.a.active()[0]
        self.assertEqual("المالك الأول", listed["author"])

    def test_author_long_truncated(self):
        r = self.a.publish("نص", author="م" * 100)
        self.assertEqual(40, len(self.a.active()[0]["author"]))


class TestActive(Ann):
    def test_newest_first(self):
        base = 1_700_000_000
        a1 = CompanionAnnouncements(self.path, now=lambda: base)
        a1.publish("أقدم")
        a2 = CompanionAnnouncements(self.path, now=lambda: base + 100)
        a2.publish("أحدث")
        listed = a2.active()
        self.assertEqual("أحدث", listed[0]["text"])
        self.assertEqual("أقدم", listed[1]["text"])

    def test_age_seconds_present(self):
        self.a.publish("نص")
        listed = self.a.active()[0]
        self.assertEqual(0, listed["age_seconds"])

    def test_expired_hidden(self):
        self.a.publish("قديم")
        later = CompanionAnnouncements(self.path, now=lambda: 1_700_000_000 + LIFETIME_SECONDS + 1)
        self.assertEqual([], later.active())

    def test_shape_clean(self):
        self.a.publish("نص")
        listed = self.a.active()[0]
        self.assertEqual(set(listed.keys()), {"id", "text", "author", "ts", "age_seconds"})


class TestCleanup(Ann):
    def test_publish_evicts_expired(self):
        self.a.publish("قديم")
        later = CompanionAnnouncements(self.path, now=lambda: 1_700_000_000 + LIFETIME_SECONDS + 1)
        r = later.publish("جديد")
        self.assertTrue(r["ok"])
        self.assertEqual(1, len(later.active()))

    def test_publish_evicts_oldest_at_cap(self):
        base = 1_700_000_000
        for i in range(MAX_ACTIVE + 2):
            a = CompanionAnnouncements(self.path, now=lambda b=base + i: b)
            a.publish("إعلان " + str(i))
        listed = a.active()
        self.assertLessEqual(len(listed), MAX_ACTIVE)
        # الأقدم أُهجر.
        self.assertFalse(any("إعلان 0" == e["text"] for e in listed))

    def test_clear_all(self):
        self.a.publish("أ"); self.a.publish("ب")
        self.assertEqual(2, self.a.clear_all())
        self.assertEqual([], self.a.active())
        self.assertEqual(0, self.a.clear_all())


class TestDurability(Ann):
    def test_survives_reload(self):
        self.a.publish("يبقى")
        a2 = CompanionAnnouncements(self.path)
        self.assertEqual("يبقى", a2.active()[0]["text"])

    def test_corrupt_lines_skipped(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("{{{\n")
            fh.write(json.dumps({"text": "سليم", "ts": 1_700_000_000}) + "\n")
        self.assertEqual(1, len(self.a.active()))

    def test_non_dict_skipped(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps([1]) + "\n")
            fh.write(json.dumps({"text": "سليم", "ts": 1_700_000_000}) + "\n")
        self.assertEqual(1, len(self.a.active()))

    def test_no_part_left(self):
        self.a.publish("نص")
        self.assertFalse(os.path.exists(self.path + ".part"))

    def test_missing_file_active_empty(self):
        self.assertEqual([], self.a.active())

    def test_default_path(self):
        p = default_announcements_path("/root")
        self.assertEqual("/root/data/link/companion_announcements.jsonl", p.replace("\\", "/"))


if __name__ == "__main__":
    unittest.main()
