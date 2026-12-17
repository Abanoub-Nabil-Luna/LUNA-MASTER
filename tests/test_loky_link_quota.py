# -*- coding: utf-8 -*-
"""اختبارات الحصص اليومية: قرار منفصل عن السحب، فشل مغلق، ذرية الكتابة.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_quota.py -q
"""

import json
import os
import tempfile
import unittest

from modules.core.loky_link_quota import CompanionQuota, DEFAULT_DAILY_QUOTA


class QuotaTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "quota.jsonl")
        self.q = CompanionQuota(self.path)

    def tearDown(self):
        self.tmp.cleanup()


class TestValidation(QuotaTestBase):
    def test_unknown_counter_rejected(self):
        d = self.q.check("dev1", "hacky")
        self.assertFalse(d["allowed"])
        self.assertIn("مغلقة", d["reason"])

    def test_blank_device_rejected(self):
        self.assertFalse(self.q.check("", "messages")["allowed"])

    def test_long_device_rejected(self):
        self.assertFalse(self.q.check("d" * 65, "messages")["allowed"])

    def test_zero_amount_rejected(self):
        self.assertFalse(self.q.check("dev1", "messages", 0)["allowed"])

    def test_negative_amount_rejected(self):
        self.assertFalse(self.q.check("dev1", "messages", -2)["allowed"])

    def test_bool_amount_rejected(self):
        self.assertFalse(self.q.check("dev1", "messages", True)["allowed"])

    def test_float_amount_rejected(self):
        self.assertFalse(self.q.check("dev1", "messages", 1.5)["allowed"])


class TestCheckConsume(QuotaTestBase):
    def test_first_use_allowed(self):
        d = self.q.check("dev1", "messages")
        self.assertTrue(d["allowed"])
        self.assertEqual(d["remaining"], DEFAULT_DAILY_QUOTA["messages"] - 1)

    def test_check_does_not_consume(self):
        for _ in range(3):
            self.q.check("dev1", "messages")
        d = self.q.check("dev1", "messages")
        # بلا consume، الاستخدام صفر.
        self.assertEqual(d["remaining"], DEFAULT_DAILY_QUOTA["messages"] - 1)

    def test_consume_accumulates(self):
        self.q.consume("dev1", "messages", 10)
        self.q.consume("dev1", "messages", 5)
        s = self.q.status("dev1")["quotas"]["messages"]
        self.assertEqual(s["used"], 15)
        self.assertEqual(s["remaining"], DEFAULT_DAILY_QUOTA["messages"] - 15)

    def test_exhaustion_blocks(self):
        q = CompanionQuota(self.path, quotas={"messages": 3})
        for _ in range(3):
            self.assertTrue(q.consume("dev1", "messages")["allowed"])
        d = q.check("dev1", "messages")
        self.assertFalse(d["allowed"])
        self.assertIn("تجاوزت", d["reason"])
        self.assertIn("الحصة", d["reason"])
        self.assertEqual(d["remaining"], 0)

    def test_consume_respects_limit(self):
        q = CompanionQuota(self.path, quotas={"attachments": 2})
        self.assertTrue(q.consume("dev1", "attachments", 2)["allowed"])
        d = q.consume("dev1", "attachments")
        self.assertFalse(d["allowed"])

    def test_over_amount_in_one_call_rejected(self):
        q = CompanionQuota(self.path, quotas={"voice_notes": 5})
        d = q.consume("dev1", "voice_notes", 6)
        self.assertFalse(d["allowed"])
        # ولا شيء حُجز:
        self.assertEqual(q.status("dev1")["quotas"]["voice_notes"]["used"], 0)

    def test_devices_independent(self):
        self.q.consume("dev1", "messages", 100)
        self.assertEqual(self.q.status("dev2")["quotas"]["messages"]["used"], 0)

    def test_bytes_quota_large(self):
        d = self.q.consume("dev1", "bytes_sent", 1024 * 1024)
        self.assertTrue(d["allowed"])
        self.assertEqual(self.q.status("dev1")["quotas"]["bytes_sent"]["used"], 1024 * 1024)


class TestDayRollover(QuotaTestBase):
    def test_new_day_resets(self):
        base = 1_700_000_000
        q1 = CompanionQuota(self.path, quotas={"messages": 2}, now=lambda: base)
        q1.consume("dev1", "messages", 2)
        self.assertFalse(q1.check("dev1", "messages")["allowed"])
        q2 = CompanionQuota(self.path, quotas={"messages": 2}, now=lambda: base + 86400)
        self.assertTrue(q2.check("dev1", "messages")["allowed"])


class TestStatusReset(QuotaTestBase):
    def test_status_shape(self):
        s = self.q.status("dev1")
        self.assertIn("day", s)
        self.assertIn("quotas", s)
        for k in DEFAULT_DAILY_QUOTA:
            self.assertIn(k, s["quotas"])
            self.assertIn("used", s["quotas"][k])
            self.assertIn("limit", s["quotas"][k])

    def test_reset_day(self):
        self.q.consume("dev1", "messages", 50)
        self.assertTrue(self.q.reset_day("dev1"))
        self.assertEqual(self.q.status("dev1")["quotas"]["messages"]["used"], 0)

    def test_reset_unknown_day_false(self):
        self.assertFalse(self.q.reset_day("ghost"))

    def test_custom_quota_ignored_for_unknown_key(self):
        q = CompanionQuota(self.path, quotas={"hacky": 1, "messages": 7})
        self.assertEqual(q.quotas["messages"], 7)
        self.assertNotIn("hacky", q.quotas)

    def test_custom_quota_ignores_non_positive(self):
        q = CompanionQuota(self.path, quotas={"messages": 0, "attachments": -5})
        self.assertEqual(q.quotas["messages"], DEFAULT_DAILY_QUOTA["messages"])
        self.assertEqual(q.quotas["attachments"], DEFAULT_DAILY_QUOTA["attachments"])


class TestDurability(QuotaTestBase):
    def test_survives_reload(self):
        self.q.consume("dev1", "notifications", 5)
        q2 = CompanionQuota(self.path)
        self.assertEqual(q2.status("dev1")["quotas"]["notifications"]["used"], 5)

    def test_corrupt_lines_skipped(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("{{\n")
            fh.write(json.dumps({"day": "2024-01-01", "device_id": "d1",
                                 "used": {"messages": 3}}) + "\n")
        q = CompanionQuota(self.path, now=lambda: 1704153600)  # 2024-01-02
        self.assertEqual(q.status("d1")["quotas"]["messages"]["used"], 0)

    def test_no_part_file_left(self):
        self.q.consume("dev1", "messages")
        self.assertFalse(os.path.exists(self.path + ".part"))

    def test_old_days_stay_readable(self):
        base = 1_700_000_000
        q1 = CompanionQuota(self.path, now=lambda: base)
        q1.consume("dev1", "messages", 4)
        q2 = CompanionQuota(self.path, now=lambda: base + 86400)
        q2.consume("dev1", "messages", 6)
        with open(self.path, "r", encoding="utf-8") as fh:
            rows = [json.loads(l) for l in fh if l.strip()]
        self.assertEqual(len(rows), 2)


if __name__ == "__main__":
    unittest.main()
