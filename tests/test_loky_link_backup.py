# -*- coding: utf-8 -*-
"""اختبارات النسخ الاحتياطي المحلي (pytest)."""

import json

import pytest

from modules.core.loky_link_backup import LocalBackupVault


def test_save_and_restore_roundtrip():
    vault = LocalBackupVault()
    settings = {"theme": "dark", "max_upload_mb": 20}
    copy = vault.save(settings, "2026-02-10T10:00")
    assert copy.valid()
    restored = vault.restore(copy.fingerprint)
    assert restored == settings


def test_max_copies_eviction():
    vault = LocalBackupVault(max_copies=3)
    for i in range(5):
        vault.save({"n": i}, "t%d" % i)
    assert vault.count() == 3
    stamps = [s for s, _ in vault.list_copies()]
    assert stamps == ["t4", "t3", "t2"]  # الأحدث أولًا، الأقدم حُذف


def test_duplicate_fingerprint_not_stored_twice():
    vault = LocalBackupVault()
    c1 = vault.save({"same": True}, "t1")
    c2 = vault.save({"same": True}, "t2")
    assert c1.fingerprint == c2.fingerprint
    assert vault.count() == 1


def test_restore_unknown_returns_none():
    vault = LocalBackupVault()
    vault.save({"a": 1}, "t1")
    assert vault.restore("deadbeef00000000") is None


def test_restore_detects_corruption():
    vault = LocalBackupVault()
    copy = vault.save({"a": 1}, "t1")
    # عبث داخلي بمحتوى النسخة (محاكاة تلف قرص)
    object.__setattr__(copy, "payload", json.dumps({"a": 2}))
    assert copy.valid() is False
    assert vault.restore(copy.fingerprint) is None


def test_non_dict_rejected():
    with pytest.raises(TypeError):
        LocalBackupVault().save(["not", "dict"], "t")


def test_bad_cap_rejected():
    with pytest.raises(ValueError):
        LocalBackupVault(max_copies=0)


def test_clear():
    vault = LocalBackupVault()
    vault.save({"a": 1}, "t1")
    vault.clear()
    assert vault.count() == 0
