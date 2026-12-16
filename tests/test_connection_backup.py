# -*- coding: utf-8 -*-
"""Tests for safe, token-free export and revoked-only connection metadata import."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from modules.integration.connection_backup import (
    BACKUP_FORMAT,
    ConnectionBackupError,
    ConnectionBackupManager,
)
from modules.integration.veio_connectors import ConnectionManager


class _Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def _manager(*records):
    manager = ConnectionManager()
    for provider, account, scopes in records:
        manager.connect(
            provider=provider,
            account=account,
            scopes=scopes,
            token_ref="vault://ref/" + account,
        )
    return manager


def test_export_document_contains_metadata_without_vault_references():
    manager = _manager(
        ("mcp", "notion", ("read_content",)),
        ("google", "user@example.test", ("mail.read",)),
    )
    document = ConnectionBackupManager(manager).export_document()
    assert document["format"] == BACKUP_FORMAT
    assert document["version"] == 1
    assert document["record_count"] == 2
    assert document["contains_personal_identifiers"] is True
    assert "token_ref" not in repr(document)
    assert "vault://ref" not in repr(document)
    assert "access_token" not in repr(document)


def test_export_preserves_status_and_scopes_but_never_authentication():
    manager = _manager(("mcp", "notion", ("read_content",)))
    manager.revoke("mcp", "notion", reason="user disconnected")
    document = ConnectionBackupManager(manager).export_document()
    row = document["records"][0]
    assert row["original_status"] == "revoked"
    assert row["scopes"] == ["read_content"]
    assert row["revoked_reason"] == "user disconnected"
    assert "token_ref" not in row


def test_export_digest_is_stable_for_same_ordered_metadata():
    manager = _manager(
        ("mcp", "notion", ("read_content",)),
        ("google", "user@example.test", ("mail.read",)),
    )
    backup = ConnectionBackupManager(manager, clock=_Clock())
    first = backup.export_document()
    second = backup.export_document()
    assert first["records"] == second["records"]
    assert first["digest"] == second["digest"]


def test_parse_exported_backup_round_trips_records():
    manager = _manager(("mcp", "notion", ("read_content",)))
    backups = ConnectionBackupManager(manager)
    document = backups.export_document()
    parsed = backups.parse_document(document)
    assert parsed.record_count == 1
    assert parsed.records[0].provider == "mcp"
    assert parsed.records[0].account == "notion"
    assert parsed.records[0].scopes == ("read_content",)


def test_preview_import_is_dry_run_until_confirmed():
    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    destination = ConnectionManager()
    backups = ConnectionBackupManager(destination)
    plan = backups.preview_import(document)
    assert len(plan.entries) == 1
    assert destination.list() == []


def test_apply_import_requires_exact_confirmation_digest():
    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    destination = ConnectionManager()
    backups = ConnectionBackupManager(destination)
    plan = backups.preview_import(document)
    with pytest.raises(ConnectionBackupError, match="confirmation digest"):
        backups.apply_import(plan, confirm_digest="wrong")
    assert destination.list() == []


def test_imported_connection_is_always_revoked_and_requires_new_login():
    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    destination = ConnectionManager()
    backups = ConnectionBackupManager(destination)
    plan = backups.preview_import(document)
    result = backups.apply_import(plan, confirm_digest=plan.plan_digest)

    assert result.imported_count == 1
    assert destination.get("mcp", "notion") is None
    row = destination.list()[0]
    assert row["status"] == "revoked"
    assert row["token_ref"] == ""
    assert row["scopes"] == ["read_content"]
    assert "sign in again" in row["revoked_reason"].lower()


def test_import_does_not_overwrite_existing_active_connection():
    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    destination = _manager(("mcp", "notion", ("update_content",)))
    existing = destination.get("mcp", "notion")
    plan = ConnectionBackupManager(destination).preview_import(document)
    result = ConnectionBackupManager(destination).apply_import(
        plan, confirm_digest=plan.plan_digest
    )

    assert result.imported_count == 0
    assert result.skipped_count == 1
    after = destination.get("mcp", "notion")
    assert after["status"] == "connected"
    assert after["scopes"] == existing["scopes"]
    assert after["token_ref"] == existing["token_ref"]


def test_import_skips_existing_revoked_metadata_record():
    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    destination = _manager(("mcp", "notion", ("read_content",)))
    destination.revoke("mcp", "notion", reason="already revoked")
    plan = ConnectionBackupManager(destination).preview_import(document)
    assert len(plan.entries) == 0
    assert len(plan.skipped) == 1


def test_preview_plan_goes_stale_if_destination_changes():
    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    destination = ConnectionManager()
    backups = ConnectionBackupManager(destination)
    plan = backups.preview_import(document)
    destination.connect(
        provider="mcp", account="other", scopes=(), token_ref=""
    )
    with pytest.raises(ConnectionBackupError, match="changed after import preview"):
        backups.apply_import(plan, confirm_digest=plan.plan_digest)


def test_preview_plan_expires_after_ttl():
    clock = _Clock()
    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source, clock=clock).export_document()
    destination = ConnectionManager()
    backups = ConnectionBackupManager(destination, clock=clock, plan_ttl_seconds=30)
    plan = backups.preview_import(document)
    clock.advance(31)
    with pytest.raises(ConnectionBackupError, match="expired"):
        backups.apply_import(plan, confirm_digest=plan.plan_digest)


def test_plan_digest_detects_tampered_entries():
    from dataclasses import replace

    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    backups = ConnectionBackupManager(ConnectionManager())
    plan = backups.preview_import(document)
    altered = replace(plan, entries=())
    with pytest.raises(ConnectionBackupError, match="content was changed"):
        backups.apply_import(altered, confirm_digest=altered.plan_digest)


@pytest.mark.parametrize(
    "document",
    [
        None,
        [],
        {"format": "other"},
        {"format": BACKUP_FORMAT, "version": 2},
        {
            "format": BACKUP_FORMAT, "version": 1, "created_at": "2026-12-16T12:00:00+00:00",
            "record_count": 0, "records": [], "digest": "wrong",
            "contains_personal_identifiers": True,
        },
    ],
)
def test_invalid_backup_documents_are_rejected(document):
    backups = ConnectionBackupManager(ConnectionManager())
    with pytest.raises(ConnectionBackupError):
        backups.parse_document(document)


@pytest.mark.parametrize(
    "secret_key",
    [
        "token_ref", "access_token", "refresh_token", "id_token",
        "client_secret", "authorization_code", "code_verifier",
        "password", "authorization",
    ],
)
def test_backup_parser_rejects_secret_fields(secret_key):
    backups = ConnectionBackupManager(ConnectionManager())
    document = {
        "format": BACKUP_FORMAT,
        "version": 1,
        "created_at": "2026-12-16T12:00:00+00:00",
        "record_count": 0,
        "records": [],
        "digest": "not-relevant",
        "contains_personal_identifiers": True,
        secret_key: "must-not-be-imported",
    }
    with pytest.raises(ConnectionBackupError, match="credential fields"):
        backups.parse_document(document)


def test_duplicate_identities_in_backup_are_rejected():
    source = _manager(("mcp", "notion", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    document["records"].append(dict(document["records"][0]))
    document["record_count"] = 2
    document.pop("digest")
    import hashlib
    import json
    payload = json.dumps(document, sort_keys=True, separators=(",", ":"))
    document["digest"] = hashlib.sha256(payload.encode()).hexdigest()
    with pytest.raises(ConnectionBackupError, match="duplicate"):
        ConnectionBackupManager(ConnectionManager()).parse_document(document)


def test_backup_parser_rejects_noncanonical_record_order():
    source = _manager(
        ("mcp", "z-notion", ("read_content",)),
        ("mcp", "a-notion", ("read_content",)),
    )
    document = ConnectionBackupManager(source).export_document()
    document["records"].reverse()
    document.pop("digest")
    import hashlib
    import json
    payload = json.dumps(document, sort_keys=True, separators=(",", ":"))
    document["digest"] = hashlib.sha256(payload.encode()).hexdigest()
    with pytest.raises(ConnectionBackupError, match="canonical order"):
        ConnectionBackupManager(ConnectionManager()).parse_document(document)


def test_export_and_import_work_with_a_persistent_connection_store(tmp_path):
    source_path = tmp_path / "source.json"
    destination_path = tmp_path / "destination.json"
    source = ConnectionManager(store_path=source_path)
    source.connect(
        provider="mcp", account="notion",
        scopes=("read_content",), token_ref="vault://opaque/notion",
    )
    document = ConnectionBackupManager(source).export_document()
    assert "vault://opaque" not in repr(document)

    destination = ConnectionManager(store_path=destination_path)
    backups = ConnectionBackupManager(destination)
    plan = backups.preview_import(document)
    result = backups.apply_import(plan, confirm_digest=plan.plan_digest)
    assert result.imported_count == 1

    restored = ConnectionManager(store_path=destination_path)
    assert restored.get("mcp", "notion") is None
    assert restored.list()[0]["status"] == "revoked"


def test_backup_size_and_record_limits_are_enforced():
    manager = ConnectionManager()
    backups = ConnectionBackupManager(manager)
    document = backups.export_document()
    document["records"] = [
        {
            "provider": "mcp",
            "account": f"account-{index}",
            "scopes": [],
            "original_status": "revoked",
            "connected_at": "",
            "revoked_at": "",
            "revoked_reason": "",
        }
        for index in range(5001)
    ]
    document["record_count"] = len(document["records"])
    with pytest.raises(ConnectionBackupError, match="record list"):
        backups.parse_document(document)


def test_backup_plan_requires_timezone_aware_clock():
    document = ConnectionBackupManager(ConnectionManager()).export_document()
    backups = ConnectionBackupManager(
        ConnectionManager(),
        clock=lambda: datetime(2026, 12, 16, 12, 0, 0),
    )
    with pytest.raises(ConnectionBackupError, match="timezone-aware"):
        backups.preview_import(document)


def test_backup_plan_reports_personal_identifier_warning():
    source = _manager(("mcp", "private-user@example.test", ("read_content",)))
    document = ConnectionBackupManager(source).export_document()
    assert document["contains_personal_identifiers"] is True
    assert document["records"][0]["account"] == "private-user@example.test"
