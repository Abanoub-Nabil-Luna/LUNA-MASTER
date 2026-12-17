# -*- coding: utf-8 -*-
"""اختبارات فحص السلامة: كل نوع عطل يُكتشف، والنظيف يمر بلا ملاحظات.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_integrity.py -q
"""

import json
import os
import tempfile
import time
import unittest

from modules.core.loky_link_integrity import IntegrityScanner

NOW = 1_700_000_000


class Integ(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.link = os.path.join(self.tmp.name, "link")
        os.makedirs(self.link)
        self.sc = IntegrityScanner(self.link, now=lambda: NOW)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, content):
        with open(os.path.join(self.link, name), "w", encoding="utf-8") as fh:
            fh.write(content)

    def mkdir(self, name):
        d = os.path.join(self.link, name)
        os.makedirs(d, exist_ok=True)
        return d


class TestEmpty(Integ):
    def test_all_missing_is_ok(self):
        """غياب كل الملفات حالة سليمة (لم يُستخدم النظام بعد)."""
        r = self.sc.scan()
        self.assertTrue(r["ok"])
        self.assertEqual(r["files_checked"], 6)
        for res in r["results"]:
            self.assertFalse(res["exists"])
            self.assertEqual(res["issues"], [])

    def test_human_summary_clean(self):
        s = self.sc.human_summary()
        self.assertIn("سليمة", s)


class TestGenericIndex(Integ):
    def test_missing_ts_flagged(self):
        self.write("messages_index.jsonl", json.dumps({"body": "x"}) + "\n")
        r = self.sc.scan()
        issues = r["results"][0]["issues"]
        self.assertEqual(1, len(issues))
        self.assertIn("haqool-naqis", issues[0])

    def test_future_ts_flagged(self):
        self.write("messages_index.jsonl", json.dumps({"ts": NOW + 10_000_000}) + "\n")
        r = self.sc.scan()
        self.assertIn("ts-mustaqbal", r["results"][0]["issues"][0])

    def test_recent_ts_ok(self):
        self.write("messages_index.jsonl", json.dumps({"ts": NOW - 100}) + "\n")
        self.assertTrue(self.sc.scan()["ok"])

    def test_corrupt_line_flagged(self):
        self.write("messages_index.jsonl", "{{{\n")
        r = self.sc.scan()
        self.assertIn("json-fasid", r["results"][0]["issues"][0])

    def test_non_dict_flagged(self):
        self.write("messages_index.jsonl", json.dumps([1]) + "\n")
        r = self.sc.scan()
        self.assertIn("layso-dict", r["results"][0]["issues"][0])


class TestVoiceIndex(Integ):
    def test_missing_file_flagged(self):
        self.write("voice_index.jsonl", json.dumps(
            {"file": "voice_abc.ogg", "mime": "audio/ogg", "ts": NOW}) + "\n")
        r = self.sc.scan()
        self.assertIn("malf-mafqood", r["results"][1]["issues"][0])

    def test_existing_file_ok(self):
        self.mkdir("voice")
        with open(os.path.join(self.link, "voice", "voice_abc.ogg"), "wb") as fh:
            fh.write(b"OggS")
        self.write("voice_index.jsonl", json.dumps(
            {"file": "voice_abc.ogg", "mime": "audio/ogg", "ts": NOW}) + "\n")
        self.assertTrue(self.sc.scan()["ok"])

    def test_unsafe_path_flagged(self):
        self.write("voice_index.jsonl", json.dumps(
            {"file": "../etc/passwd", "mime": "audio/ogg", "ts": NOW}) + "\n")
        r = self.sc.scan()
        self.assertIn("masar-ghair-amien", r["results"][1]["issues"][0])

    def test_absolute_path_flagged(self):
        self.write("voice_index.jsonl", json.dumps(
            {"file": "/etc/passwd", "mime": "audio/ogg", "ts": NOW}) + "\n")
        r = self.sc.scan()
        self.assertIn("masar-ghair-amien", r["results"][1]["issues"][0])


class TestAttachmentsIndex(Integ):
    def _mk_upload(self, stored, size):
        up = self.mkdir("uploads")
        with open(os.path.join(up, stored), "wb") as fh:
            fh.write(b"x" * size)

    def test_existing_and_matching_ok(self):
        self._mk_upload("a1b2c3d4", 100)
        self.write("attachments_index.jsonl", json.dumps(
            {"stored_name": "a1b2c3d4", "mime": "image/jpeg",
             "size_bytes": 100, "ts": NOW}) + "\n")
        self.assertTrue(self.sc.scan()["ok"])

    def test_missing_file_flagged(self):
        self.write("attachments_index.jsonl", json.dumps(
            {"stored_name": "nonexistent", "mime": "image/jpeg",
             "size_bytes": 5, "ts": NOW}) + "\n")
        r = self.sc.scan()
        self.assertIn("malf-mafqood", r["results"][2]["issues"][0])

    def test_size_mismatch_flagged(self):
        self._mk_upload("a1b2c3d4", 100)
        self.write("attachments_index.jsonl", json.dumps(
            {"stored_name": "a1b2c3d4", "mime": "image/jpeg",
             "size_bytes": 999, "ts": NOW}) + "\n")
        r = self.sc.scan()
        self.assertIn("hajm-mukhalif", r["results"][2]["issues"][0])

    def test_unsafe_name_flagged(self):
        self.write("attachments_index.jsonl", json.dumps(
            {"stored_name": "../evil", "mime": "image/jpeg",
             "size_bytes": 1, "ts": NOW}) + "\n")
        r = self.sc.scan()
        self.assertIn("ism-ghair-amien", r["results"][2]["issues"][0])

    def test_missing_fields_flagged(self):
        self.write("attachments_index.jsonl", json.dumps({"ts": NOW}) + "\n")
        r = self.sc.scan()
        self.assertIn("haqool-naqis", r["results"][2]["issues"][0])


class TestNotifications(Integ):
    def test_missing_source_flagged(self):
        self.write("notifications.jsonl", json.dumps({"received_at": NOW}) + "\n")
        r = self.sc.scan()
        self.assertIn("haqool-naqis", r["results"][3]["issues"][0])

    def test_future_received_flagged(self):
        self.write("notifications.jsonl", json.dumps(
            {"source": "wa", "received_at": NOW + 999_999}) + "\n")
        r = self.sc.scan()
        self.assertIn("ts-mustaqbal", r["results"][3]["issues"][0])

    def test_clean_ok(self):
        self.write("notifications.jsonl", json.dumps(
            {"source": "wa", "received_at": NOW - 5}) + "\n")
        self.assertTrue(self.sc.scan()["ok"])


class TestMetricsQuota(Integ):
    def test_metrics_bad_counters_flagged(self):
        self.write("companion_metrics.jsonl", json.dumps(
            {"day": "2024-01-01", "device_id": "d1", "counters": "ليس قاموسًا"}) + "\n")
        r = self.sc.scan()
        self.assertIn("counters-laysa-dict", r["results"][4]["issues"][0])

    def test_quota_bad_used_flagged(self):
        self.write("companion_quota.jsonl", json.dumps(
            {"day": "2024-01-01", "device_id": "d1", "used": []}) + "\n")
        r = self.sc.scan()
        self.assertIn("used-laysa-dict", r["results"][5]["issues"][0])

    def test_clean_metrics_quota_ok(self):
        self.write("companion_metrics.jsonl", json.dumps(
            {"day": "2024-01-01", "device_id": "d1", "counters": {"messages": 1}}) + "\n")
        self.write("companion_quota.jsonl", json.dumps(
            {"day": "2024-01-01", "device_id": "d1", "used": {"messages": 2}}) + "\n")
        self.assertTrue(self.sc.scan()["ok"])


class TestAggregation(Integ):
    def test_multiple_files_aggregated(self):
        self.write("messages_index.jsonl", "{{{\n")
        self.write("notifications.jsonl", json.dumps({"x": 1}) + "\n")
        r = self.sc.scan()
        self.assertFalse(r["ok"])
        self.assertEqual(r["total_issues"], 2)
        self.assertEqual(len(r["results"]), 6)

    def test_summary_counts_failures(self):
        self.write("messages_index.jsonl", "{{{\n")
        s = self.sc.human_summary()
        self.assertIn("مشاكل", s)

    def test_no_user_content_in_report(self):
        """التقرير يحمل أسماء تقنية فقط — بلا نص رسائل."""
        self.write("messages_index.jsonl", json.dumps(
            {"ts": NOW, "body": "سر شخصي جدًا لا يجب أن يظهر"}) + "\n")
        blob = json.dumps(self.sc.scan(), ensure_ascii=False)
        self.assertNotIn("سر شخصي", blob)


if __name__ == "__main__":
    unittest.main()
