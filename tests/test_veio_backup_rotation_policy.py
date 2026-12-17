# -*- coding: utf-8 -*-
"""اختبارات سياسة تدوير النسخ — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_backup_rotation_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_backup_rotation_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fill(mod, ages, sizes=None):
    policy = mod.BackupRotationPolicy(keep=2)
    sizes = sizes or [100] * len(ages)
    for index, (age, size) in enumerate(zip(ages, sizes)):
        policy.add_backup(f"b{index}", age, size)
    return policy


def test_keeps_newest_beyond_keep_deleted(mod):
    policy = _fill(mod, ages=[1, 5, 10, 20])
    plan = policy.plan()
    assert plan["delete"] == ["b3", "b2"]
    assert plan["kept"] == 2
    assert plan["freed_bytes"] == 200


def test_age_limit_deletes_old_even_within_keep(mod):
    policy = mod.BackupRotationPolicy(keep=3, max_age_days=7)
    policy.add_backup("fresh", 1, 500)
    policy.add_backup("old1", 10, 300)
    policy.add_backup("old2", 40, 200)
    plan = policy.plan()
    assert plan["delete"] == ["old2", "old1"]
    assert plan["kept"] == 1


def test_last_backup_never_deleted(mod):
    policy = mod.BackupRotationPolicy(keep=1, max_age_days=1)
    policy.add_backup("single", 365, 1000)
    plan = policy.plan()
    assert plan["delete"] == []
    assert plan["kept"] == 1


def test_skipped_malformed_entries(mod):
    policy = mod.BackupRotationPolicy(keep=1)
    policy.add_backup("", 5, 100)          # معرف فارغ
    policy.add_backup("neg", -1, 100)      # عمر سالب
    policy.add_backup("bad-size", 2, -5)   # حجم سالب
    policy.add_backup("dup", 2, 50)        # غير مكرر — أول إدخال
    policy.add_backup("dup", 3, 50)        # مكرر ⇒ تجاهل
    policy.add_backup("ok", 2, 50)
    assert policy.count() == 1
    assert policy.plan()["skipped"] == 5


def test_ordering_deterministic_same_age(mod):
    policy = mod.BackupRotationPolicy(keep=1)
    policy.add_backup("ب-نفس", 5, 10)
    policy.add_backup("أ-نفس", 5, 10)
    plan = policy.plan()
    assert plan["delete"] == sorted(plan["delete"])
    assert "أ-نفس" in plan["delete"]  # كسر التعادل بالمعرف


def test_total_size_and_count(mod):
    policy = _fill(mod, ages=[1, 2, 3], sizes=[10, 20, 30])
    assert policy.total_size() == 60
    assert policy.count() == 3


def test_init_validation(mod):
    for bad_keep in (0, -1, True, "خمسة", 1.5):
        with pytest.raises(mod.RotationError):
            mod.BackupRotationPolicy(keep=bad_keep)
    for bad_age in (0, -5, True, "شهر"):
        with pytest.raises(mod.RotationError):
            mod.BackupRotationPolicy(keep=3, max_age_days=bad_age)


def test_freed_bytes_only_from_deleted(mod):
    policy = _fill(mod, ages=[1, 2, 3, 4], sizes=[100, 200, 300, 400])
    plan = policy.plan()
    deleted = plan["delete"]
    expected = sum(size for index, size in enumerate([400, 300, 200, 100])
                   if f"b{index}" in deleted)
    assert plan["freed_bytes"] == expected


def test_backup_dict_shape(mod):
    policy = mod.BackupRotationPolicy(keep=1)
    policy.add_backup("x", 3, 9)
    # الشكل الداخلي عبر plan فقط — الشكل العام:
    plan = policy.plan()
    assert set(plan) == {"delete", "kept", "freed_bytes", "skipped"}
