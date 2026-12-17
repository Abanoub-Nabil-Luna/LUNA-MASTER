# -*- coding: utf-8 -*-
"""اختبارات التصدير: قراءة فقط، حد سطور، فساد متخطى، ذرية الحفظ، بلا محتوى ثنائي.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_export.py -q
"""

import json
import os
import tempfile
import unittest

from modules.core.loky_link_export import CompanionExporter


class Exp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.link = os.path.join(self.tmp.name, "link")
        os.makedirs(self.link)
        self.ex = CompanionExporter(self.link, now=lambda: 1_700_000_000)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, lines):
        with open(os.path.join(self.link, name), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")


class TestCollect(Exp):
    def test_empty_dir_all_zero(self):
        b = self.ex.collect()
        for key in CompanionExporter.EXPORTABLE:
            self.assertEqual(0, b["sources"][key]["count"])
            self.assertEqual(0, b["sources"][key]["skipped_corrupt"])

    def test_reads_rows(self):
        self.write("notifications.jsonl", [
            json.dumps({"source": "wa", "received_at": 1}),
            json.dumps({"source": "tg", "received_at": 2}),
        ])
        b = self.ex.collect()
        self.assertEqual(2, b["sources"]["notifications"]["count"])
        self.assertEqual(2, b["sources"]["notifications"]["rows"][1]["received_at"])

    def test_corrupt_skipped_and_counted(self):
        self.write("notifications.jsonl", [
            "{{{",
            json.dumps({"source": "wa", "received_at": 1}),
            "بدون-شكل",
        ])
        b = self.ex.collect()
        src = b["sources"]["notifications"]
        self.assertEqual(1, src["count"])
        self.assertEqual(2, src["skipped_corrupt"])

    def test_limit_applied_keeps_newest(self):
        rows = [json.dumps({"i": i}) for i in range(100)]
        self.write("companion_metrics.jsonl", rows)
        b = self.ex.collect(limit_per_source=10)
        src = b["sources"]["metrics"]
        self.assertEqual(10, src["count"])
        self.assertEqual(99, src["rows"][-1]["i"])
        self.assertEqual(90, src["rows"][0]["i"])

    def test_limit_min_one(self):
        self.write("companion_metrics.jsonl", [json.dumps({"i": 1})])
        b = self.ex.collect(limit_per_source=0)
        self.assertEqual(1, b["sources"]["metrics"]["count"])

    def test_limit_capped_50000(self):
        b = self.ex.collect(limit_per_source=999_999)
        self.assertEqual(50_000, b["limit_per_source"])

    def test_export_shape_stable(self):
        b = self.ex.collect()
        self.assertEqual(b["kind"], "companion_export")
        self.assertEqual(b["exported_ts"], 1_700_000_000)
        self.assertEqual(set(b["sources"].keys()), set(CompanionExporter.EXPORTABLE))


class TestSave(Exp):
    def test_save_writes_valid_json(self):
        self.write("chat_history_index.jsonl", [json.dumps({"text": "مرحبا", "ts": 1})])
        out = os.path.join(self.tmp.name, "out")
        r = self.ex.save(out)
        self.assertTrue(r["ok"])
        self.assertTrue(os.path.isfile(r["path"]))
        with open(r["path"], "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertEqual(1, data["sources"]["chat_history"]["count"])

    def test_save_filename_pattern(self):
        r = self.ex.save(os.path.join(self.tmp.name, "out"))
        self.assertIn("companion_export_", os.path.basename(r["path"]))
        self.assertTrue(r["path"].endswith(".json"))

    def test_no_part_left(self):
        out = os.path.join(self.tmp.name, "out")
        r = self.ex.save(out)
        self.assertFalse(os.path.exists(r["path"] + ".part"))

    def test_size_matches_file(self):
        self.write("notifications.jsonl", [json.dumps({"source": "x", "received_at": 1})])
        r = self.ex.save(os.path.join(self.tmp.name, "out"))
        self.assertEqual(os.path.getsize(r["path"]), r["size_bytes"])

    def test_bad_out_dir_reported(self):
        # مسار ملف موجود مسبقًا كمجلد مطلوب: استخدم ملفًا عائقًا.
        blocker = os.path.join(self.tmp.name, "blocker")
        with open(blocker, "w") as fh:
            fh.write("x")
        r = self.ex.save(os.path.join(blocker, "sub"))
        self.assertFalse(r["ok"])
        self.assertIn("error", r)


class TestSummary(Exp):
    def test_summary_lists_sources(self):
        self.write("notifications.jsonl", [json.dumps({"source": "x", "received_at": 1})])
        s = self.ex.summary()
        self.assertIn("notifications=1", s)
        self.assertIn("chat_history=0", s)

    def test_summary_mentions_corrupt(self):
        self.write("audit.jsonl", ["{{{", json.dumps({"type": "test", "ts": 1})])
        s = self.ex.summary()
        self.assertIn("فاسدة متخطاة: 1", s)

    def test_summary_clean_no_corrupt_note(self):
        s = self.ex.summary()
        self.assertNotIn("فاسدة", s)


class TestReadOnly(Exp):
    def test_collect_does_not_modify(self):
        self.write("notifications.jsonl", [json.dumps({"source": "x", "received_at": 1})])
        before = os.listdir(self.link)
        self.ex.collect()
        self.assertEqual(before, os.listdir(self.link))

    def test_no_binary_content_exported(self):
        """التصدير نصي فقط: لا حقل محتوى ثنائي في أي سطر محفوظ."""
        self.write("chat_history_index.jsonl", [
            json.dumps({"text": "نص", "ts": 1, "file": "voice_x.ogg"}),
        ])
        out = os.path.join(self.tmp.name, "out")
        r = self.ex.save(out)
        with open(r["path"], "rb") as fh:
            blob = fh.read()
        # الملف المشار ذكره باسمه فقط — لا محتواه الثنائي.
        self.assertNotIn(b"OggS", blob)


if __name__ == "__main__":
    unittest.main()
