# -*- coding: utf-8 -*-
"""اختبارات سياسة قفل مساحة العمل — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_workspace_lock_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_workspace_lock_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_acquire_free_lock(mod):
    policy = mod.WorkspaceLockPolicy()
    result = policy.acquire("جلسة-أ", 0, 10)
    assert result["action"] == "acquired"
    assert result["expires_at"] == 10


def test_denied_while_alive(mod):
    policy = mod.WorkspaceLockPolicy()
    policy.acquire("أ", 0, 10)
    result = policy.acquire("ب", 5, 10)
    assert result["action"] == "denied"
    assert "مقفول" in result["reason"]


def test_same_owner_renews(mod):
    policy = mod.WorkspaceLockPolicy()
    policy.acquire("أ", 0, 10)
    result = policy.acquire("أ", 5, 10)
    assert result["action"] == "renewed"


def test_expired_lock_stolen(mod):
    policy = mod.WorkspaceLockPolicy()
    policy.acquire("أ", 0, 10)
    result = policy.acquire("ب", 10, 5)  # دورة 10 = انتهت صلاحية أ
    assert result["action"] == "acquired"
    assert policy.stats()["steals"] == 1


def test_release_by_owner(mod):
    policy = mod.WorkspaceLockPolicy()
    policy.acquire("أ", 0, 10)
    result = policy.release("أ", 3)
    assert result["action"] == "released"
    assert policy.holder(3)["owner"] is None


def test_release_by_other_denied(mod):
    policy = mod.WorkspaceLockPolicy()
    policy.acquire("أ", 0, 10)
    result = policy.release("ب", 3)
    assert result["action"] == "denied"


def test_release_without_lock_noop(mod):
    result = mod.WorkspaceLockPolicy().release("أ", 0)
    assert result["action"] == "noop"


def test_holder_expiry(mod):
    policy = mod.WorkspaceLockPolicy()
    policy.acquire("أ", 0, 5)
    assert policy.holder(4)["owner"] == "أ"
    assert policy.holder(5)["owner"] is None  # cycle 5 ≥ expires 5


def test_holder_validation(mod):
    policy = mod.WorkspaceLockPolicy()
    for bad in (-1, True, "دورة"):
        with pytest.raises(mod.LockError):
            policy.holder(bad)


def test_acquire_validation(mod):
    policy = mod.WorkspaceLockPolicy()
    for bad_owner in ("", "س", None, 42):
        with pytest.raises(mod.LockError):
            policy.acquire(bad_owner, 0, 10)
    for bad_ttl in (0, 601, True, "عشر"):
        with pytest.raises(mod.LockError):
            policy.acquire("مالك-سليم", 0, bad_ttl)
    for bad_cycle in (-1, True, "دورة"):
        with pytest.raises(mod.LockError):
            policy.acquire("مالك-سليم", bad_cycle, 10)


def test_stats_shape(mod):
    stats = mod.WorkspaceLockPolicy().stats()
    assert set(stats) == {"steals", "locked"}
    assert stats["locked"] is False


def test_constants(mod):
    assert mod.MIN_TTL == 1 and mod.MAX_TTL == 600
