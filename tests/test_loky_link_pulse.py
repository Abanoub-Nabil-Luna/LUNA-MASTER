# -*- coding: utf-8 -*-
"""اختبارات نبضة الحالة: CompanionPulse وبناء العدادات الافتراضي.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_pulse.py -q
"""

import json
import os
import tempfile
import time
import unittest

from modules.core.loky_link_pulse import CompanionPulse, build_default_counters


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def advance(self, s):
        self.t += s


class TestSafeCounters(unittest.TestCase):
    def setUp(self):
        self.pulse = CompanionPulse(now=FakeClock())

    def test_counts_named_keys_only(self):
        c = self.pulse._safe_counters({"messages_total": 3, "junk": 9})
        self.assertEqual(c["messages_total"], 3)
        self.assertNotIn("junk", c)

    def test_missing_keys_default_zero(self):
        c = self.pulse._safe_counters({})
        for v in c.values():
            self.assertEqual(v, 0)
        self.assertEqual(len(c), 6)

    def test_negative_clamped(self):
        c = self.pulse._safe_counters({"errors_total": -5})
        self.assertEqual(c["errors_total"], 0)

    def test_non_numeric_coerced_to_zero(self):
        c = self.pulse._safe_counters({"devices_paired": "not-a-number"})
        self.assertEqual(c["devices_paired"], 0)

    def test_float_truncated(self):
        c = self.pulse._safe_counters({"attachments_total": 7.9})
        self.assertEqual(c["attachments_total"], 7)


class TestDevicesView(unittest.TestCase):
    def setUp(self):
        self.pulse = CompanionPulse(now=FakeClock())

    def test_device_id_truncated_to_8(self):
        v = self.pulse._devices_view({"abcdefghijklmnop": ["messages:read"]})
        self.assertEqual(v[0]["device_short"], "abcdefgh")

    def test_scopes_sorted_deduped(self):
        v = self.pulse._devices_view({
            "dev": ["voice:send", "messages:read", "voice:send"]
        })
        self.assertEqual(v[0]["scopes"], ["messages:read", "voice:send"])
        self.assertEqual(v[0]["scopes_count"], 2)

    def test_none_scopes_safe(self):
        v = self.pulse._devices_view({"dev": None})
        self.assertEqual(v[0]["scopes"], [])
        self.assertEqual(v[0]["scopes_count"], 0)

    def test_view_sorted_by_short_id(self):
        v = self.pulse._devices_view({"zzzz": [], "aaaa": []})
        self.assertEqual([d["device_short"] for d in v], ["aaaa", "zzzz"])

    def test_empty_input(self):
        self.assertEqual(self.pulse._devices_view(None), [])
        self.assertEqual(self.pulse._devices_view({}), [])


class TestPulsePayload(unittest.TestCase):
    def test_shape_and_ready(self):
        clock = FakeClock()
        pulse = CompanionPulse(now=clock)
        p = pulse.payload()
        self.assertTrue(p["ok"])
        self.assertEqual(p["kind"], "pulse")
        self.assertTrue(p["server_ready"])
        self.assertEqual(p["ts"], 1000)
        self.assertIn("counters", p)

    def test_cache_within_ttl(self):
        clock = FakeClock()
        calls = []

        def counters():
            calls.append(1)
            return {"messages_total": 1}

        pulse = CompanionPulse(counters_provider=counters, now=clock)
        p1 = pulse.payload()
        clock.advance(1.0)
        p2 = pulse.payload()
        self.assertEqual(len(calls), 1)  # كاش
        self.assertEqual(p1, p2)

    def test_cache_expires_after_ttl(self):
        clock = FakeClock()
        calls = []

        def counters():
            calls.append(1)
            return {"messages_total": 1}

        pulse = CompanionPulse(counters_provider=counters, now=clock)
        pulse.payload()
        clock.advance(3.0)  # > 2 ثوانٍ
        pulse.payload()
        self.assertEqual(len(calls), 2)

    def test_devices_view_appended_each_call(self):
        pulse = CompanionPulse(now=FakeClock())
        p = pulse.payload(scopes_by_device={"dev1": ["messages:read"]})
        self.assertEqual(p["devices"][0]["device_short"], "dev1")
        p2 = pulse.payload(scopes_by_device={"dev2": []})
        self.assertEqual(p2["devices"][0]["device_short"], "dev2")

    def test_no_user_content_ever(self):
        """الحمولة لا تحمل نصوص مستخدم — مفاتيحها مغلقة."""
        pulse = CompanionPulse(counters_provider=lambda: {"messages_total": 5}, now=FakeClock())
        p = pulse.payload(scopes_by_device={"x" * 40: ["messages:read"]})
        blob = json.dumps(p)
        self.assertNotIn("x" * 40, blob)  # المعرف الكامل ممنوع
        self.assertNotIn("text", blob)
        self.assertNotIn("title", blob)


class TestBuildDefaultCounters(unittest.TestCase):
    def test_empty_root_returns_zeros(self):
        with tempfile.TemporaryDirectory() as root:
            c = build_default_counters(root)
            self.assertEqual(sum(c.values()), 0)
            self.assertEqual(len(c), 6)

    def test_counts_lines_of_indexes(self):
        with tempfile.TemporaryDirectory() as root:
            link = os.path.join(root, "data", "link")
            os.makedirs(link)
            with open(os.path.join(link, "messages_index.jsonl"), "w", encoding="utf-8") as fh:
                fh.write("{}\n{}\n{}\n")
            with open(os.path.join(link, "notifications.jsonl"), "w", encoding="utf-8") as fh:
                fh.write("{}\n")
            c = build_default_counters(root)
            self.assertEqual(c["messages_total"], 3)
            self.assertEqual(c["notifications_total"], 1)
            self.assertEqual(c["attachments_total"], 0)

    def test_devices_dict_counted(self):
        with tempfile.TemporaryDirectory() as root:
            link = os.path.join(root, "data", "link")
            os.makedirs(link)
            with open(os.path.join(link, "devices.json"), "w", encoding="utf-8") as fh:
                json.dump({"d1": {"k": "v"}, "d2": {"k": "v"}}, fh)
            c = build_default_counters(root)
            self.assertEqual(c["devices_paired"], 2)

    def test_devices_list_counted(self):
        with tempfile.TemporaryDirectory() as root:
            link = os.path.join(root, "data", "link")
            os.makedirs(link)
            with open(os.path.join(link, "devices.json"), "w", encoding="utf-8") as fh:
                json.dump([1, 2, 3], fh)
            c = build_default_counters(root)
            self.assertEqual(c["devices_paired"], 3)

    def test_corrupt_devices_ignored(self):
        with tempfile.TemporaryDirectory() as root:
            link = os.path.join(root, "data", "link")
            os.makedirs(link)
            with open(os.path.join(link, "devices.json"), "w", encoding="utf-8") as fh:
                fh.write("{{{{بافل"))
            c = build_default_counters(root)
            self.assertEqual(c["devices_paired"], 0)

    def test_never_raises_on_bad_root(self):
        # مجلد غير موجود أصلًا: لا استثناء.
        c = build_default_counters(os.path.join(tempfile.gettempdir(), "لا-يوجد-هذا-المجلد-98765"))
        self.assertEqual(len(c), 6)


if __name__ == "__main__":
    unittest.main()
