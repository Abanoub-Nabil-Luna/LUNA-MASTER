# -*- coding: utf-8 -*-
"""اختبارات سجل الأجهزة: منح/سحب نطاق، إبطال، عرض آمن، بقاء عبر الإعادة.

الاختبارات مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
تشغيل: python3 -m pytest tests/test_loky_link_device_registry.py -q
"""

import json
import os
import tempfile
import unittest

from modules.core.loky_link_device_registry import (
    CompanionDeviceRegistry, KNOWN_SCOPES, OWNER_GRANTED_SCOPES, DEFAULT_SCOPES,
)


class RegistryBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "devices.json")
        self.r = CompanionDeviceRegistry(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def register_ok(self, did="dev1", label="هاتفي"):
        out = self.r.register(did, label)
        self.assertTrue(out["ok"], out)


class TestRegister(RegistryBase):
    def test_new_device_gets_default_scopes(self):
        out = self.register_ok()
        self.assertEqual(out["scopes"], sorted(DEFAULT_SCOPES))
        # النطاقات غير الافتراضية ليست فيه.
        for s in OWNER_GRANTED_SCOPES:
            self.assertNotIn(s, out["scopes"])

    def test_duplicate_register_rejected(self):
        self.register_ok()
        out = self.r.register("dev1", "مرة ثانية")
        self.assertFalse(out["ok"])
        self.assertIn("مسبقًا", out["error"])

    def test_blank_id_rejected(self):
        self.assertFalse(self.r.register("", "x")["ok"])
        self.assertFalse(self.r.register("   ", "x")["ok"])

    def test_long_id_rejected(self):
        self.assertFalse(self.r.register("d" * 65)["ok"])

    def test_label_cleaned(self):
        self.register_ok("dev1", "  هاتفي\nالشخصي  ")
        listed = self.r.list_devices()[0]
        self.assertEqual(listed["label"], "هاتفي الشخصي")
        self.assertNotIn("\n", listed["label"])

    def test_label_truncated_to_40(self):
        self.register_ok("dev1", "ط" * 100)
        self.assertEqual(len(self.r.list_devices()[0]["label"]), 40)

    def test_non_string_label_safe(self):
        out = self.r.register("dev1", 12345)
        self.assertTrue(out["ok"])
        self.assertEqual(self.r.list_devices()[0]["label"], "")


class TestScopes(RegistryBase):
    def test_has_scope_true_for_granted(self):
        self.register_ok()
        self.assertTrue(self.r.has_scope("dev1", "messages:read"))

    def test_has_scope_false_for_owner_scopes(self):
        self.register_ok()
        for s in OWNER_GRANTED_SCOPES:
            self.assertFalse(self.r.has_scope("dev1", s))

    def test_grant_owner_scope(self):
        self.register_ok()
        out = self.r.grant_scope("dev1", "attachments:send")
        self.assertTrue(out["ok"])
        self.assertTrue(self.r.has_scope("dev1", "attachments:send"))

    def test_grant_unknown_scope_rejected(self):
        self.register_ok()
        self.assertFalse(self.r.grant_scope("dev1", "root:everything")["ok"])

    def test_grant_twice_is_idempotent(self):
        self.register_ok()
        self.r.grant_scope("dev1", "notifications:read")
        out = self.r.grant_scope("dev1", "notifications:read")
        self.assertTrue(out["ok"])
        self.assertTrue(out.get("already"))

    def test_grant_unregistered_rejected(self):
        self.assertFalse(self.r.grant_scope("ghost", "messages:read")["ok"])

    def test_revoke_scope_immediate(self):
        self.register_ok()
        self.assertTrue(self.r.has_scope("dev1", "messages:send"))
        self.r.revoke_scope("dev1", "messages:send")
        self.assertFalse(self.r.has_scope("dev1", "messages:send"))

    def test_has_scope_unknown_scope_false(self):
        self.register_ok()
        self.assertFalse(self.r.has_scope("dev1", "junk:scope"))

    def test_has_scope_unregistered_false(self):
        self.assertFalse(self.r.has_scope("ghost", "messages:read"))


class TestRevokeDevice(RegistryBase):
    def test_revoke_kills_all_scopes(self):
        self.register_ok()
        self.r.grant_scope("dev1", "attachments:send")
        out = self.r.revoke_device("dev1")
        self.assertTrue(out["ok"])
        for s in KNOWN_SCOPES:
            self.assertFalse(self.r.has_scope("dev1", s))

    def test_revoked_device_cannot_be_regranted(self):
        self.register_ok()
        self.r.revoke_device("dev1")
        out = self.r.grant_scope("dev1", "messages:read")
        self.assertFalse(out["ok"])
        self.assertIn("أعد الإقران", out["error"])

    def test_revoke_unregistered_rejected(self):
        self.assertFalse(self.r.revoke_device("ghost")["ok"])

    def test_revoked_stays_in_list_with_flag(self):
        self.register_ok()
        self.r.revoke_device("dev1")
        listed = self.r.list_devices()[0]
        self.assertTrue(listed["revoked"])
        self.assertEqual(listed["scopes"], [])


class TestListDisplay(RegistryBase):
    def test_device_id_truncated(self):
        self.r.register("abcdefghijklmnop", "x")
        self.assertEqual(self.r.list_devices()[0]["device_short"], "abcdefgh")

    def test_list_sorted(self):
        self.r.register("zzz", "a")
        self.r.register("aaa", "b")
        shorts = [d["device_short"] for d in self.r.list_devices()]
        self.assertEqual(shorts, sorted(shorts))

    def test_no_full_id_in_display(self):
        self.r.register("x" * 40, "ي")
        blob = json.dumps(self.r.list_devices())
        self.assertNotIn("x" * 40, blob)

    def test_known_scopes_listing(self):
        self.assertEqual(len(self.r.known_scopes()), len(KNOWN_SCOPES))
        for s in OWNER_GRANTED_SCOPES:
            self.assertIn(s, self.r.known_scopes())


class TestDurability(RegistryBase):
    def test_survives_reload(self):
        self.register_ok()
        self.r.grant_scope("dev1", "attachments:send")
        r2 = CompanionDeviceRegistry(self.path)
        self.assertTrue(r2.has_scope("dev1", "attachments:send"))

    def test_corrupt_file_starts_empty(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("{{{بافل")
        r = CompanionDeviceRegistry(self.path)
        self.assertEqual(r.list_devices(), [])

    def test_wrong_shape_starts_empty(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump([1, 2, 3], fh)
        r = CompanionDeviceRegistry(self.path)
        self.assertEqual(r.list_devices(), [])

    def test_no_part_left_after_save(self):
        self.register_ok()
        self.assertFalse(os.path.exists(self.path + ".part"))

    def test_grant_timestamp_recorded(self):
        self.register_ok()
        self.r.grant_scope("dev1", "attachments:send")
        with open(self.path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self.assertIn("attachments:send", data["devices"]["dev1"]["scope_grants"])


if __name__ == "__main__":
    unittest.main()
