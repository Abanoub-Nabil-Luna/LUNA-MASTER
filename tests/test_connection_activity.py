# -*- coding: utf-8 -*-
"""Tests for append-only, hash-chained, privacy-filtered connection activity."""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from modules.integration.connection_activity import (
    GENESIS_DIGEST,
    ConnectionActivityError,
    ConnectionActivityLedger,
    project_connection_activity_payload,
)




def test_application_audit_projection_keeps_only_allowlisted_operational_fields(tmp_path):
    payload = {
        "provider": "slack",
        "action": "messages.send",
        "decision": "deny",
        "reason_code": "scope_missing",
        "reason": "free-form explanation must not be persisted",
        "account_fingerprint": "opaque-account-hash",
        "request_digest": "opaque-request-hash",
        "email": "private-user@example.test",
        "access_token": "never-store-this",
        "extra_context": "drop this",
    }
    projected = project_connection_activity_payload(payload)
    assert projected == {
        "provider": "slack",
        "action": "messages.send",
        "decision": "deny",
        "reason_code": "scope_missing",
    }

    ledger = _ledger(tmp_path / "activity.json")
    event = ledger.append("connection_scope_preflight", projected)
    stored = (tmp_path / "activity.json").read_text(encoding="utf-8")
    assert event.provider == "slack"
    assert event.action == "messages.send"
    assert "private-user@example.test" not in stored
    assert "never-store-this" not in stored
    assert "opaque-account-hash" not in stored
    assert "free-form explanation" not in stored


class _Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds=1):
        self.value += timedelta(seconds=seconds)


def _ledger(path, **kwargs):
    return ConnectionActivityLedger(path, **kwargs)


def test_missing_ledger_verifies_as_empty(tmp_path):
    result = _ledger(tmp_path / "activity.json").verify()
    assert result.valid is True
    assert result.event_count == 0
    assert result.head_digest == GENESIS_DIGEST


def test_append_creates_one_valid_hash_chained_event(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    event = ledger.append(
        "connection_action_denied",
        {
            "provider": "google",
            "action": "mail.send",
            "status": "denied",
            "decision": "deny",
            "reason_code": "scope_missing",
        },
    )
    assert event.sequence == 1
    assert event.previous_digest == GENESIS_DIGEST
    assert len(event.digest) == 64
    verified = ledger.verify()
    assert verified.valid is True
    assert verified.event_count == 1
    assert verified.head_digest == event.digest


def test_second_ledger_instance_reads_the_persisted_chain(tmp_path):
    path = tmp_path / "activity.json"
    first = _ledger(path)
    first.append("connection_health_checked", {"provider": "mcp", "status": "healthy"})
    second = _ledger(path)
    result = second.verify()
    assert result.valid is True
    assert result.event_count == 1
    assert result.head_digest == first.verify().head_digest


def test_append_extends_previous_digest_and_increments_sequence(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    first = ledger.append("connection_created", {"provider": "notion"})
    second = ledger.append("connection_revoked", {"provider": "notion"})
    assert second.sequence == 2
    assert second.previous_digest == first.digest
    assert second.digest != first.digest
    assert ledger.verify().event_count == 2


@pytest.mark.parametrize(
    "key",
    [
        "account", "account_name", "email", "user", "user_id", "username",
        "access_token", "refresh_token", "id_token", "token", "token_ref",
        "client_secret", "authorization", "authorization_code",
        "code_verifier", "password", "payload", "arguments", "response",
        "headers", "body", "prompt", "message",
    ],
)
def test_sensitive_or_personal_fields_are_rejected(tmp_path, key):
    ledger = _ledger(tmp_path / "activity.json")
    with pytest.raises(ConnectionActivityError, match="personal or secret"):
        ledger.append("connection_action", {key: "should-not-be-stored"})
    assert ledger.verify().event_count == 0


def test_unknown_payload_fields_are_not_persisted(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    event = ledger.append(
        "connection_usage_denied",
        {
            "provider": "slack",
            "action": "messages.send",
            "reason_code": "daily_limit",
            "arbitrary_context": "drop this field",
        },
    )
    assert event.provider == "slack"
    assert "arbitrary_context" not in repr(event.to_dict())
    assert "drop this field" not in (tmp_path / "activity.json").read_text(encoding="utf-8")


def test_account_identifiers_never_appear_in_export_or_query(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    ledger.append(
        "connection_action_denied",
        {"provider": "google", "action": "mail.read", "reason_code": "scope_missing"},
    )
    document = ledger.export_document()
    page = ledger.query(provider="google")
    account = "private-user@example.test"
    assert account not in repr(document)
    assert account not in repr(page.to_dict())
    assert "token_ref" not in repr(document)


def test_scope_digest_is_allowed_but_must_be_sha256(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    valid = "a" * 64
    event = ledger.append(
        "oauth_scope_reviewed",
        {"provider": "google", "scope_digest": valid},
    )
    assert event.scope_digest == valid
    with pytest.raises(ConnectionActivityError, match="scope digest"):
        ledger.append(
            "oauth_scope_reviewed",
            {"provider": "google", "scope_digest": "short"},
        )


def test_event_name_and_provider_identifiers_are_validated(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    for name in ("", "../bad", "NotLowercase", "bad event"):
        with pytest.raises(ConnectionActivityError):
            ledger.append(name)
    with pytest.raises(ConnectionActivityError):
        ledger.append("connection_action", {"provider": "../provider"})
    assert ledger.verify().event_count == 0


def test_action_and_reason_code_values_are_bounded_and_normalized(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    with pytest.raises(ConnectionActivityError):
        ledger.append("connection_action", {"action": "bad action"})
    with pytest.raises(ConnectionActivityError):
        ledger.append("connection_action", {"reason_code": "BAD_REASON"})
    with pytest.raises(ConnectionActivityError):
        ledger.append("connection_action", {"reason_code": "x" * 121})


def test_units_and_request_ids_are_bounded(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    with pytest.raises(ConnectionActivityError):
        ledger.append("usage_reserved", {"units": -1})
    with pytest.raises(ConnectionActivityError):
        ledger.append("usage_reserved", {"units": True})
    with pytest.raises(ConnectionActivityError):
        ledger.append("usage_reserved", {"request_id": "bad id with spaces"})
    event = ledger.append(
        "usage_reserved",
        {"units": 12, "request_id": "run:001", "source": "apps_center"},
    )
    assert event.units == 12
    assert event.request_id == "run:001"


def test_query_filters_provider_event_and_action(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    ledger.append("connection_action_allowed", {"provider": "google", "action": "mail.read"})
    ledger.append("connection_action_denied", {"provider": "slack", "action": "messages.send"})
    ledger.append("connection_action_allowed", {"provider": "google", "action": "drive.read"})
    assert ledger.query(provider="google").total_matching == 2
    assert ledger.query(event_name="connection_action_denied").total_matching == 1
    assert ledger.query(action="messages.send").events[0].provider == "slack"


def test_query_supports_lossless_forward_paging(tmp_path):
    clock = _Clock()
    ledger = _ledger(tmp_path / "activity.json", clock=clock)
    for index in range(5):
        ledger.append("connection_probe", {"provider": "mcp", "request_id": f"probe-{index}"})
        clock.advance()

    first = ledger.query(limit=2)
    assert [item.sequence for item in first.events] == [1, 2]
    assert first.total_matching == 5
    assert first.next_sequence == 2

    second = ledger.query(after_sequence=first.next_sequence, limit=2)
    assert [item.sequence for item in second.events] == [3, 4]
    assert second.total_matching == 3
    assert second.next_sequence == 4

    third = ledger.query(after_sequence=second.next_sequence, limit=2)
    assert [item.sequence for item in third.events] == [5]
    assert third.next_sequence == 5

    exhausted = ledger.query(after_sequence=third.next_sequence, limit=2)
    assert exhausted.events == ()
    assert exhausted.next_sequence is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"after_sequence": -1},
        {"after_sequence": True},
        {"limit": 0},
        {"limit": 1001},
        {"provider": "../bad"},
        {"action": "not an action"},
    ],
)
def test_query_rejects_invalid_filters_and_limits(tmp_path, kwargs):
    with pytest.raises(ConnectionActivityError):
        _ledger(tmp_path / "activity.json").query(**kwargs)


def test_export_document_digest_covers_verified_chain(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    ledger.append("connection_created", {"provider": "notion"})
    document = ledger.export_document()
    payload = {key: value for key, value in document.items() if key != "export_digest"}
    encoded = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    assert document["export_digest"] == hashlib.sha256(encoded).hexdigest()
    assert document["head_digest"] == ledger.verify().head_digest


def test_manual_event_mutation_is_detected(tmp_path):
    path = tmp_path / "activity.json"
    ledger = _ledger(path)
    ledger.append("connection_created", {"provider": "notion"})
    document = json.loads(path.read_text(encoding="utf-8"))
    document["events"][0]["provider"] = "slack"
    path.write_text(json.dumps(document), encoding="utf-8")
    assert ledger.verify().valid is False
    with pytest.raises(ConnectionActivityError):
        ledger.append("connection_created", {"provider": "github"})


def test_chain_head_tampering_is_detected(tmp_path):
    path = tmp_path / "activity.json"
    ledger = _ledger(path)
    ledger.append("connection_created", {"provider": "notion"})
    document = json.loads(path.read_text(encoding="utf-8"))
    document["head_digest"] = "0" * 64
    path.write_text(json.dumps(document), encoding="utf-8")
    assert ledger.verify().valid is False


def test_sequence_tampering_is_detected(tmp_path):
    path = tmp_path / "activity.json"
    ledger = _ledger(path)
    ledger.append("connection_created", {"provider": "notion"})
    ledger.append("connection_revoked", {"provider": "notion"})
    document = json.loads(path.read_text(encoding="utf-8"))
    document["events"][1]["sequence"] = 4
    path.write_text(json.dumps(document), encoding="utf-8")
    assert ledger.verify().valid is False


def test_previous_digest_tampering_is_detected(tmp_path):
    path = tmp_path / "activity.json"
    ledger = _ledger(path)
    ledger.append("connection_created", {"provider": "notion"})
    ledger.append("connection_revoked", {"provider": "notion"})
    document = json.loads(path.read_text(encoding="utf-8"))
    document["events"][1]["previous_digest"] = "f" * 64
    path.write_text(json.dumps(document), encoding="utf-8")
    assert ledger.verify().valid is False


def test_malformed_existing_json_fails_closed_and_is_not_overwritten(tmp_path):
    path = tmp_path / "activity.json"
    path.write_text("{broken", encoding="utf-8")
    ledger = _ledger(path)
    assert ledger.verify().valid is False
    with pytest.raises(ConnectionActivityError):
        ledger.append("connection_created")
    assert path.read_text(encoding="utf-8") == "{broken"


def test_unsupported_ledger_schema_fails_closed(tmp_path):
    path = tmp_path / "activity.json"
    path.write_text(json.dumps({
        "format": "other", "version": 99,
        "events": [], "head_digest": GENESIS_DIGEST,
    }), encoding="utf-8")
    with pytest.raises(ConnectionActivityError, match="unsupported"):
        _ledger(path).query()


def test_activity_store_enforces_capacity_without_dropping_old_history(tmp_path):
    ledger = _ledger(tmp_path / "activity.json", max_events=10)
    for index in range(10):
        ledger.append("connection_probe", {"provider": "mcp", "request_id": str(index)})
    with pytest.raises(ConnectionActivityError, match="capacity"):
        ledger.append("connection_probe", {"provider": "mcp"})
    assert ledger.verify().event_count == 10


def test_activity_store_enforces_file_size_limit(tmp_path):
    path = tmp_path / "activity.json"
    path.write_text(" " * 4097, encoding="utf-8")
    ledger = _ledger(path, max_bytes=4096)
    with pytest.raises(ConnectionActivityError, match="size"):
        ledger.query()


def test_activity_store_rejects_path_traversal(tmp_path):
    with pytest.raises(ConnectionActivityError):
        _ledger(tmp_path / ".." / "activity.json").append("connection_created")


def test_activity_store_rejects_symlinked_parent_when_supported(tmp_path):
    target = tmp_path / "real"
    target.mkdir()
    link = tmp_path / "linked"
    try:
        link.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are not available on this platform")
    with pytest.raises(ConnectionActivityError, match="reparse point"):
        _ledger(link / "activity.json").append("connection_created")


def test_non_timezone_aware_clock_is_rejected(tmp_path):
    ledger = _ledger(
        tmp_path / "activity.json",
        clock=lambda: datetime(2026, 12, 16, 12, 0, 0),
    )
    with pytest.raises(ConnectionActivityError, match="timezone-aware"):
        ledger.append("connection_created")


def test_concurrent_appends_preserve_a_single_valid_chain(tmp_path):
    ledger = _ledger(tmp_path / "activity.json", max_events=100)

    def write(index):
        return ledger.append(
            "connection_health_checked",
            {"provider": "mcp", "action": "tools.list", "request_id": f"check-{index}"},
        )

    with ThreadPoolExecutor(max_workers=12) as executor:
        list(executor.map(write, range(60)))
    verified = ledger.verify()
    assert verified.valid is True
    assert verified.event_count == 60
    page = ledger.query(limit=100)
    assert len(page.events) == 60
    assert len({item.event_id for item in page.events}) == 60


def test_concurrent_ledger_instances_share_the_same_file_lock(tmp_path):
    path = tmp_path / "activity.json"
    ledgers = [_ledger(path) for _ in range(4)]

    def write(pair):
        instance, index = pair
        return ledgers[instance].append(
            "connection_probe",
            {"provider": "mcp", "request_id": f"{instance}-{index}"},
        )

    pairs = [(instance, index) for instance in range(4) for index in range(10)]
    with ThreadPoolExecutor(max_workers=12) as executor:
        list(executor.map(write, pairs))
    result = _ledger(path).verify()
    assert result.valid is True
    assert result.event_count == 40


def test_atomic_write_failure_does_not_replace_existing_ledger(tmp_path, monkeypatch):
    import modules.integration.connection_activity as activity_module

    path = tmp_path / "activity.json"
    ledger = _ledger(path)
    ledger.append("connection_created", {"provider": "notion"})
    before = path.read_bytes()
    original = activity_module.os.replace

    def fail_replace(*_args):
        raise OSError("simulated atomic replace failure")

    monkeypatch.setattr(activity_module.os, "replace", fail_replace)
    with pytest.raises(OSError, match="simulated"):
        ledger.append("connection_revoked", {"provider": "notion"})
    monkeypatch.setattr(activity_module.os, "replace", original)
    assert path.read_bytes() == before
    assert ledger.verify().event_count == 1
    assert ledger.append("connection_revoked", {"provider": "notion"}).sequence == 2


def test_event_export_is_stable_for_a_fixed_clock(tmp_path):
    clock = _Clock()
    ledger = _ledger(tmp_path / "activity.json", clock=clock)
    ledger.append("connection_created", {"provider": "notion", "action": "tools.list"})
    first = ledger.export_document()
    second = ledger.export_document()
    assert first == second


def test_event_source_and_status_fields_are_bounded(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    with pytest.raises(ConnectionActivityError):
        ledger.append("connection_status", {"source": "x" * 81})
    with pytest.raises(ConnectionActivityError):
        ledger.append("connection_status", {"status": "x" * 41})


def test_export_and_query_never_return_input_payload_objects(tmp_path):
    ledger = _ledger(tmp_path / "activity.json")
    raw = {"provider": "google", "action": "mail.read"}
    ledger.append("connection_action_allowed", raw)
    raw["action"] = "exfiltrate"
    result = ledger.query()
    assert result.events[0].action == "mail.read"
    assert "exfiltrate" not in repr(ledger.export_document())
