# -*- coding: utf-8 -*-
"""اختبارات الصيانة الموحدة: تسجيل، تنفيذ آمن، فشل جزئي، مهام افتراضية.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_housekeeping.py -q
"""

import json
import os
import tempfile
import unittest

from modules.core.loky_link_housekeeping import CompanionHousekeeping, default_tasks


class HK(unittest.TestCase):
    def setUp(self):
        self.hk = CompanionHousekeeping(now=lambda: 1000.0)


class TestRegister(HK):
    def test_valid_name_registered(self):
        self.hk.register("prune_x", lambda: {"ok": True})
        self.assertEqual(self.hk.task_names(), ["prune_x"])

    def test_invalid_name_ignored(self):
        self.hk.register("bad name!", lambda: {"ok": True})
        self.hk.register("", lambda: {"ok": True})
        self.assertEqual(self.hk.task_names(), [])

    def test_sorted_names(self):
        self.hk.register("zeta", lambda: {"ok": True})
        self.hk.register("alpha", lambda: {"ok": True})
        self.assertEqual(self.hk.task_names(), ["alpha", "zeta"])


class TestRunAll(HK):
    def test_empty_run_ok(self):
        r = self.hk.run_all()
        self.assertTrue(r["ok"])
        self.assertEqual(r["tasks_total"], 0)

    def test_success_shape(self):
        self.hk.register("a", lambda: {"ok": True, "detail": "d1"})
        r = self.hk.run_all()
        self.assertTrue(r["ok"])
        self.assertEqual(r["tasks_ok"], 1)
        self.assertEqual(r["results"][0]["task"], "a")
        self.assertEqual(r["results"][0]["detail"], "d1")

    def test_task_exception_caught(self):
        def boom():
            raise RuntimeError("انفجرت")
        self.hk.register("boom", boom)
        self.hk.register("good", lambda: {"ok": True})
        r = self.hk.run_all()
        self.assertFalse(r["ok"])  # فشل واحد يفسد ok الكلي
        self.assertEqual(r["tasks_ok"], 1)
        self.assertEqual(r["tasks_failed"], 1)
        self.assertIn("انفجرت", r["results"][0]["detail"])

    def test_non_dict_result_treated_failed(self):
        self.hk.register("bad", lambda: 42)
        r = self.hk.run_all()
        self.assertFalse(r["ok"])
        self.assertEqual(r["tasks_failed"], 1)

    def test_failed_task_result_without_ok(self):
        self.hk.register("soft", lambda: {"ok": False, "error": "قديمة"})
        r = self.hk.run_all()
        self.assertFalse(r["ok"])
        self.assertIn("قديمة", r["results"][0]["detail"])

    def test_error_detail_truncated(self):
        def boom():
            raise RuntimeError("ط" * 1000)
        self.hk.register("boom", boom)
        r = self.hk.run_all()
        self.assertLessEqual(len(r["results"][0]["detail"]), 200)

    def test_timestamps_bounded(self):
        self.hk.register("a", lambda: {"ok": True})
        r = self.hk.run_all()
        self.assertGreaterEqual(r["finished_ts"], r["started_ts"])

    def test_results_sorted_by_name(self):
        self.hk.register("z", lambda: {"ok": True})
        self.hk.register("a", lambda: {"ok": True})
        names = [x["task"] for x in self.hk.run_all()["results"]]
        self.assertEqual(names, ["a", "z"])


class TestDefaultTasks(unittest.TestCase):
    def test_two_default_tasks_registered(self):
        with tempfile.TemporaryDirectory() as root:
            tasks = default_tasks(root)
            self.assertIn("prune_metrics", tasks)
            self.assertIn("compact_quota", tasks)
            self.assertEqual(len(tasks), 2)

    def test_prune_metrics_runs_on_empty(self):
        with tempfile.TemporaryDirectory() as root:
            r = default_tasks(root)["prune_metrics"]()
            self.assertTrue(r["ok"])

    def test_compact_quota_empty_ok(self):
        with tempfile.TemporaryDirectory() as root:
            r = default_tasks(root)["compact_quota"]()
            self.assertTrue(r["ok"])
            self.assertEqual(r["detail"], "empty")

    def test_compact_quota_keeps_14_days(self):
        import time
        with tempfile.TemporaryDirectory() as root:
            from modules.core.loky_link_quota import default_quota_path
            path = default_quota_path(root)
            base = 1_700_000_000
            with open(path, "w", encoding="utf-8") as fh:
                for i in range(20):
                    fh.write(json.dumps({
                        "day": time.strftime("%Y-%m-%d", time.localtime(base + i * 86400)),
                        "device_id": "d1",
                        "used": {"messages": i},
                    }) + "\n")
            r = default_tasks(root)["compact_quota"]()
            self.assertTrue(r["ok"])
            self.assertEqual(r["detail"], "kept_days=14")
            with open(path, "r", encoding="utf-8") as fh:
                rows = [json.loads(l) for l in fh if l.strip()]
            self.assertEqual(len(rows), 14)

    def test_compact_quota_corrupt_lines_dropped(self):
        with tempfile.TemporaryDirectory() as root:
            from modules.core.loky_link_quota import default_quota_path
            path = default_quota_path(root)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("{{{\n")
                fh.write(json.dumps({"day": "2024-01-01", "device_id": "d",
                                     "used": {"messages": 1}}) + "\n")
            r = default_tasks(root)["compact_quota"]()
            self.assertTrue(r["ok"])
            # السطر الفاسد حذف في إعادة الكتابة (السليمان بقى).
            with open(path, "r", encoding="utf-8") as fh:
                rows = [json.loads(l) for l in fh if l.strip()]
            self.assertEqual(len(rows), 1)

    def test_run_all_with_defaults(self):
        with tempfile.TemporaryDirectory() as root:
            hk = CompanionHousekeeping()
            for name, fn in default_tasks(root).items():
                hk.register(name, fn)
            r = hk.run_all()
            self.assertTrue(r["ok"])
            self.assertEqual(r["tasks_ok"], 2)


if __name__ == "__main__":
    unittest.main()
