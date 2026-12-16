# -*- coding: utf-8 -*-
"""Persistence, corruption and compare-and-swap tests for named policy profiles."""
from __future__ import annotations

import json

import pytest

from modules.integration.integration_policy_profiles import (
    ConnectionPolicyProfileManager,
    PolicyProfileError,
)
from modules.integration.integration_policy_profile_store import (
    STORE_FORMAT,
    ConnectionPolicyProfileStore,
    PolicyProfileStoreError,
)


def test_missing_store_is_seeded_from_safe_builtin_profiles(tmp_path):
    path = tmp_path / "profiles.json"
    manager = ConnectionPolicyProfileManager()
    store = ConnectionPolicyProfileStore(path)
    digest = store.load_or_create(manager)
    assert path.is_file()
    assert len(digest) == 64
    assert store.verify()["valid"] is True
    assert manager.active_profile_id == "balanced"
    assert store.verify()["profile_count"] == 4


def test_active_profile_survives_application_restart(tmp_path):
    path = tmp_path / "profiles.json"
    store = ConnectionPolicyProfileStore(path)
    manager = ConnectionPolicyProfileManager()
    store.load_or_create(manager)
    plan = manager.prepare_activate("strict")
    manager.apply(plan, confirm_digest=plan.plan_digest)
    store.save(manager, expected_digest=store.digest())

    reopened = ConnectionPolicyProfileManager()
    store.load_into(reopened)
    assert reopened.active_profile_id == "strict"
    assert reopened.catalog_digest() == manager.catalog_digest()


def test_compare_and_swap_rejects_stale_profile_writes(tmp_path):
    path = tmp_path / "profiles.json"
    store_a = ConnectionPolicyProfileStore(path)
    manager_a = ConnectionPolicyProfileManager()
    digest = store_a.load_or_create(manager_a)

    store_b = ConnectionPolicyProfileStore(path)
    manager_b = ConnectionPolicyProfileManager()
    store_b.load_into(manager_b)
    plan = manager_b.prepare_activate("strict")
    manager_b.apply(plan, confirm_digest=plan.plan_digest)
    store_b.save(manager_b, expected_digest=digest)

    with pytest.raises(PolicyProfileStoreError, match="changed since"):
        store_a.save(manager_a, expected_digest=digest)


def test_load_or_create_never_resets_a_corrupt_profile_catalog(tmp_path):
    path = tmp_path / "profiles.json"
    path.write_text("{broken", encoding="utf-8")
    store = ConnectionPolicyProfileStore(path)
    with pytest.raises(PolicyProfileStoreError):
        store.load_or_create(ConnectionPolicyProfileManager())
    assert path.read_text(encoding="utf-8") == "{broken"


def test_unsupported_store_schema_fails_closed(tmp_path):
    path = tmp_path / "profiles.json"
    path.write_text(json.dumps({
        "format": STORE_FORMAT,
        "version": 999,
        "catalog": {},
    }), encoding="utf-8")
    with pytest.raises(PolicyProfileStoreError, match="schema"):
        ConnectionPolicyProfileStore(path).load_into(ConnectionPolicyProfileManager())


def test_catalog_tampering_is_rejected_even_with_well_formed_json(tmp_path):
    path = tmp_path / "profiles.json"
    store = ConnectionPolicyProfileStore(path)
    store.load_or_create(ConnectionPolicyProfileManager())
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["catalog"]["active_profile_id"] = "developer"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(PolicyProfileStoreError, match="validation"):
        store.load_into(ConnectionPolicyProfileManager())


def test_profile_store_contains_no_account_identifiers_or_credentials(tmp_path):
    path = tmp_path / "profiles.json"
    store = ConnectionPolicyProfileStore(path)
    store.load_or_create(ConnectionPolicyProfileManager())
    raw = path.read_text(encoding="utf-8").lower()
    assert "access_token" not in raw
    assert "refresh_token" not in raw
    assert "client_secret" not in raw
    assert "account" not in raw


def test_two_store_instances_observe_committed_profile_catalog(tmp_path):
    path = tmp_path / "profiles.json"
    first_store = ConnectionPolicyProfileStore(path)
    manager = ConnectionPolicyProfileManager()
    first_store.load_or_create(manager)
    second_store = ConnectionPolicyProfileStore(path)
    second = ConnectionPolicyProfileManager()
    second_store.load_into(second)
    plan = second.prepare_activate("read_only")
    second.apply(plan, confirm_digest=plan.plan_digest)
    second_store.save(second, expected_digest=first_store.digest())

    first = ConnectionPolicyProfileManager()
    first_store.load_into(first)
    assert first.active_profile_id == "read_only"


def test_store_verify_reports_invalid_catalog_without_overwriting_it(tmp_path):
    path = tmp_path / "profiles.json"
    path.write_text("not json", encoding="utf-8")
    result = ConnectionPolicyProfileStore(path).verify()
    assert result["valid"] is False
    assert result["exists"] is True
    assert path.read_text(encoding="utf-8") == "not json"


def test_oversized_profile_store_is_rejected(tmp_path):
    path = tmp_path / "profiles.json"
    path.write_bytes(b"x" * (2 * 1024 * 1024 + 1))
    with pytest.raises(PolicyProfileStoreError, match="size"):
        ConnectionPolicyProfileStore(path).load_into(ConnectionPolicyProfileManager())


def test_symlinked_profile_store_path_is_rejected_when_supported(tmp_path):
    target = tmp_path / "real.json"
    linked = tmp_path / "linked.json"
    target.write_text("{}", encoding="utf-8")
    try:
        linked.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("file symlinks are not available on this platform")
    with pytest.raises(PolicyProfileStoreError, match="reparse point"):
        ConnectionPolicyProfileStore(linked).load_into(ConnectionPolicyProfileManager())


def test_save_requires_a_policy_profile_manager():
    with pytest.raises(PolicyProfileStoreError, match="ConnectionPolicyProfileManager"):
        ConnectionPolicyProfileStore("profiles.json").save({"profiles": []})
