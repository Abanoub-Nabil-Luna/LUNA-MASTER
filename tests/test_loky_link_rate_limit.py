# -*- coding: utf-8 -*-
"""اختبارات محدد المعدل: نافذة منزلقة، رفض مع انتظار، تنظيف، حدود مخصصة.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_rate_limit.py -q
"""

import unittest

from modules.core.loky_link_rate_limit import (
    CompanionRateLimiter, DEFAULT_PER_MINUTE, MAX_TRACKED_KEYS, default_rate_limits,
)


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def advance(self, s):
        self.t += s


class RL(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.rl = CompanionRateLimiter(per_minute=5, now=self.clock)


class TestValidation(RL):
    def test_blank_device_rejected(self):
        r = self.rl.allow("", "/v1/ping")
        self.assertFalse(r["allowed"])
        self.assertIn("غير صالح", r["reason"])

    def test_whitespace_device_rejected(self):
        self.assertFalse(self.rl.allow("   ", "/v1/ping")["allowed"])

    def test_long_device_rejected(self):
        self.assertFalse(self.rl.allow("d" * 65, "/v1/ping")["allowed"])

    def test_route_must_start_slash(self):
        self.assertFalse(self.rl.allow("d1", "v1/ping")["allowed"])
        self.assertFalse(self.rl.allow("d1", "")["allowed"])

    def test_invalid_per_minute_rejected(self):
        for bad in (0, -5, True, 2.5, "x"):
            with self.assertRaises(ValueError):
                CompanionRateLimiter(per_minute=bad)


class TestSlidingWindow(RL):
    def test_under_limit_allowed(self):
        for i in range(5):
            r = self.rl.allow("d1", "/v1/ping")
            self.assertTrue(r["allowed"], "الطلب " + str(i))
        self.assertEqual(0, r["remaining"])

    def test_over_limit_denied_with_retry(self):
        for _ in range(5):
            self.rl.allow("d1", "/v1/ping")
        r = self.rl.allow("d1", "/v1/ping")
        self.assertFalse(r["allowed"])
        self.assertIn("حد المعدل", r["reason"])
        self.assertTrue(r["retry_after_seconds"] >= 1)

    def test_window_slides(self):
        for _ in range(5):
            self.rl.allow("d1", "/v1/ping")
        self.assertFalse(self.rl.allow("d1", "/v1/ping")["allowed"])
        self.clock.advance(61)
        self.assertTrue(self.rl.allow("d1", "/v1/ping")["allowed"])

    def test_partial_slide(self):
        self.rl.allow("d1", "/v1/ping")  # t=1000
        self.clock.advance(30)
        for _ in range(4):
            self.rl.allow("d1", "/v1/ping")
        self.assertFalse(self.rl.allow("d1", "/v1/ping")["allowed"])
        self.clock.advance(31)  # أول ضربة خرجت من النافذة
        self.assertTrue(self.rl.allow("d1", "/v1/ping")["allowed"])


class TestIsolation(RL):
    def test_devices_independent(self):
        for _ in range(5):
            self.rl.allow("d1", "/v1/ping")
        self.assertTrue(self.rl.allow("d2", "/v1/ping")["allowed"])

    def test_routes_independent(self):
        for _ in range(5):
            self.rl.allow("d1", "/v1/ping")
        self.assertTrue(self.rl.allow("d1", "/v1/voice")["allowed"])


class TestDiagnostics(RL):
    def test_used_counts(self):
        self.rl.allow("d1", "/v1/ping")
        self.rl.allow("d1", "/v1/ping")
        self.assertEqual(2, self.rl.used("d1", "/v1/ping"))
        self.assertEqual(0, self.rl.used("d2", "/v1/ping"))

    def test_used_prunes_window(self):
        self.rl.allow("d1", "/v1/ping")
        self.clock.advance(61)
        self.assertEqual(0, self.rl.used("d1", "/v1/ping"))

    def test_reset_device(self):
        self.rl.allow("d1", "/v1/ping")
        self.rl.allow("d1", "/v1/voice")
        self.assertEqual(2, self.rl.reset_device("d1"))
        self.assertTrue(self.rl.allow("d1", "/v1/ping")["allowed"])

    def test_reset_unknown_zero(self):
        self.assertEqual(0, self.rl.reset_device("ghost"))

    def test_tracked_cleans_stale(self):
        self.rl.allow("d1", "/v1/ping")
        self.clock.advance(120)
        self.assertEqual(0, self.rl.tracked())


class TestMemoryBound(unittest.TestCase):
    def test_eviction_keeps_bound(self):
        clock = FakeClock()
        rl = CompanionRateLimiter(per_minute=1000, now=clock)
        for i in range(MAX_TRACKED_KEYS + 50):
            rl.allow("dev" + str(i), "/v1/ping")
        self.assertLessEqual(rl.tracked(), MAX_TRACKED_KEYS)


class TestDefaults(unittest.TestCase):
    def test_default_limit_60(self):
        self.assertEqual(60, DEFAULT_PER_MINUTE)
        clock = FakeClock()
        rl = CompanionRateLimiter(now=clock)
        for _ in range(60):
            self.assertTrue(rl.allow("d", "/x")["allowed"])
        self.assertFalse(rl.allow("d", "/x")["allowed"])

    def test_default_route_limits_shape(self):
        limits = default_rate_limits()
        self.assertEqual(20, limits["/v1/attachments"])
        self.assertEqual(120, limits["/v1/notifications"])
        self.assertEqual(240, limits["/v1/companion/pulse"])


if __name__ == "__main__":
    unittest.main()
