# -*- coding: utf-8 -*-
"""اختبارات مقاييس الرفيق: عدادات مغلقة، ذرية الكتابة، الدوران، الملخص.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_metrics.py -q
"""

import json
import os
import tempfile
import unittest

from modules.core.loky_link_metrics import CompanionMetrics, COUNTER_KEYS, MAX_DAYS_KEPT


class MetricsTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "metrics.jsonl")
        self.m = CompanionMetrics(self.path)

    def tearDown(self):
        self.tmp.cleanup()


class TestRecord(MetricsTestBase):
    def test_record_increments(self):
        r1 = self.m.record("dev1", "messages")
        r2 = self.m.record("dev1", "messages")
        self.assertTrue(r1["ok"] and r2["ok"])
        self.assertEqual(r2["counters"]["messages"], 2)

    def test_unknown_counter_rejected(self):
        r = self.m.record("dev1", "hacky_counter")
        self.assertFalse(r["ok"])
        self.assertIn("مغلقة", r["error"])

    def test_zero_and_negative_rejected(self):
        self.assertFalse(self.m.record("dev1", "messages", 0)["ok"])
        self.assertFalse(self.m.record("dev1", "messages", -3)["ok"])

    def test_bad_amount_rejected(self):
        self.assertFalse(self.m.record("dev1", "messages", "abc")["ok"])

    def test_blank_device_rejected(self):
        self.assertFalse(self.m.record("", "messages")["ok"])
        self.assertFalse(self.m.record("   ", "messages")["ok"])

    def test_long_device_rejected(self):
        self.assertFalse(self.m.record("d" * 65, "messages")["ok"])

    def test_bytes_sent_accumulates(self):
        self.m.record("dev1", "bytes_sent", 1024)
        self.m.record("dev1", "bytes_sent", 2048)
        s = self.m.summary("dev1")
        self.assertEqual(s["rows"][0]["counters"]["bytes_sent"], 3072)

    def test_all_counter_keys_accepted(self):
        for k in COUNTER_KEYS:
            r = self.m.record("dev1", k)
            self.assertTrue(r["ok"], "عداد مفترض مسموح: " + k)


class TestSeparation(MetricsTestBase):
    def test_devices_separated(self):
        self.m.record("dev1", "messages", 5)
        self.m.record("dev2", "messages", 7)
        s1 = self.m.summary("dev1")["rows"][0]["counters"]["messages"]
        s2 = self.m.summary("dev2")["rows"][0]["counters"]["messages"]
        self.assertEqual(s1, 5)
        self.assertEqual(s2, 7)

    def test_no_user_content_stored(self):
        """السطر لا يحمل إلا يومًا ومعرفًا وعدادات — بلا نص."""
        self.m.record("dev1", "notifications", 1)
        with open(self.path, "r", encoding="utf-8") as fh:
            line = json.loads(fh.readline())
        self.assertEqual(set(line.keys()), {"day", "device_id", "counters"})


class TestSummaryTotals(MetricsTestBase):
    def test_summary_limits_days(self):
        # تسجيل أيام بأزمنة مختلفة عبر حقن now.
        import time
        base = 1_700_000_000
        for i in range(5):
            m = CompanionMetrics(self.path, now=lambda b=base + i * 86400: b)
            m.record("dev1", "messages")
        s = self.m.summary("dev1", days=3)
        self.assertEqual(s["days"], 3)

    def test_summary_min_one_day(self):
        self.m.record("dev1", "messages")
        self.assertEqual(self.m.summary("dev1", days=0)["days"], 1)

    def test_summary_caps_at_max(self):
        s = self.m.summary("dev1", days=99999)
        self.assertEqual(s["days"], 0)  # لا أسطر أصلًا
        # والسقف لا يرمي.
        self.assertEqual(MAX_DAYS_KEPT, 90)

    def test_totals_across_days(self):
        import time
        base = 1_700_000_000
        m1 = CompanionMetrics(self.path, now=lambda: base)
        m2 = CompanionMetrics(self.path, now=lambda: base + 86400)
        m1.record("dev1", "messages", 2)
        m2.record("dev1", "messages", 3)
        t = self.m.totals("dev1")
        self.assertEqual(t["messages"], 5)

    def test_totals_for_unknown_device(self):
        t = self.m.totals("ghost")
        self.assertEqual(sum(t.values()), 0)

    def test_empty_file_summary(self):
        self.assertEqual(self.m.summary()["days"], 0)


class TestCorruption(MetricsTestBase):
    def test_corrupt_lines_skipped(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("{{{\n")
            fh.write(json.dumps({"day": "2024-01-01", "device_id": "d1",
                                 "counters": {"messages": 1}}) + "\n")
            fh.write("break\n")
        s = self.m.summary()
        self.assertEqual(s["days"], 1)

    def test_non_dict_lines_skipped(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps([1, 2]) + "\n")
            fh.write(json.dumps({"day": "2024-01-02", "device_id": "d2",
                                 "counters": {"voice_notes": 4}}) + "\n")
        self.assertEqual(self.m.summary()["days"], 1)

    def test_part_file_not_read(self):
        with open(self.path + ".part", "w", encoding="utf-8") as fh:
            fh.write("خردة")
        self.assertEqual(self.m.summary()["days"], 0)


class TestPrune(MetricsTestBase):
    def test_prune_keeps_recent(self):
        import time
        base = 1_700_000_000
        rows = []
        for i in range(5):
            m = CompanionMetrics(self.path, now=lambda b=base + i * 86400: b)
            m.record("dev1", "messages")
        # اكتب يدويًا أسطرًا قديمة وقريبة.
        with open(self.path, "w", encoding="utf-8") as fh:
            for i in range(5):
                fh.write(json.dumps({
                    "day": time.strftime("%Y-%m-%d", time.localtime(base + i * 86400)),
                    "device_id": "dev1",
                    "counters": {"messages": i},
                }) + "\n")
        dropped = self.m.prune(keep_days=2)
        self.assertEqual(dropped, 3)
        self.assertEqual(self.m.summary()["days"], 2)

    def test_prune_empty_noop(self):
        self.assertEqual(self.m.prune(), 0)

    def test_prune_min_one_day(self):
        self.m.record("dev1", "messages")
        dropped = self.m.prune(keep_days=0)
        self.assertEqual(dropped, 0)
        self.assertEqual(self.m.summary()["days"], 1)


class TestAtomicity(MetricsTestBase):
    def test_no_part_left_after_record(self):
        self.m.record("dev1", "messages")
        self.assertFalse(os.path.exists(self.path + ".part"))

    def test_file_valid_jsonl_after_record(self):
        self.m.record("dev1", "messages")
        self.m.record("dev1", "attachments", 2)
        with open(self.path, "r", encoding="utf-8") as fh:
            lines = [json.loads(l) for l in fh if l.strip()]
        self.assertEqual(len(lines), 1)  # نفس اليوم/الجهاز دمج
        self.assertEqual(lines[0]["counters"]["messages"], 1)
        self.assertEqual(lines[0]["counters"]["attachments"], 2)


if __name__ == "__main__":
    unittest.main()
