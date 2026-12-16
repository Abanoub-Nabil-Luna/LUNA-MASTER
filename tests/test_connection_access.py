# -*- coding: utf-8 -*-
"""Tests for least-privilege connection preflight before the central VEIO gate."""
from __future__ import annotations

import pytest

from modules.integration.connection_access import (
    AccessDecision,
    ConnectionAccessError,
    ConnectionActionRequest,
    ConnectionScopeGuard,
)
from modules.integration.connection_policy import ScopeAccess
from modules.integration.veio_connectors import ConnectionManager


def _manager(provider="google", account="user@example.com", scopes=None):
    manager = ConnectionManager()
    manager.connect(
        provider=provider,
        account=account,
        scopes=tuple(scopes or (
            "https://www.googleapis.com/auth/gmail.readonly",
        )),
        token_ref="",
    )
    return manager


def _request(**overrides):
    values = {
        "provider": "google",
        "account": "user@example.com",
        "action": "search_mail",
        "description": "Search the mailbox for the requested sender.",
        "permission": "network",
        "minimum_access": ScopeAccess.READ,
        "all_of": ("mail.search",),
        "any_of": (),
        "destructive": False,
        "risk": "low",
    }
    values.update(overrides)
    return ConnectionActionRequest(**values)


def test_read_action_with_matching_scope_is_allowed_by_preflight():
    guard = ConnectionScopeGuard(_manager())
    decision = guard.evaluate(_request(), {"query": "from:teacher@example.com"})

    assert decision.decision is AccessDecision.ALLOW
    assert decision.reason_code == "scope_covered"
    assert decision.central_approval_required is True
    assert decision.supporting_scopes == (
        "https://www.googleapis.com/auth/gmail.readonly",
    )


def test_preflight_never_claims_to_have_granted_central_permission():
    guard = ConnectionScopeGuard(_manager())
    decision = guard.evaluate(_request(), {"query": "hello"})
    assert decision.decision is AccessDecision.NEEDS_APPROVAL
    assert decision.central_approval_required is True
    assert "existing central approval gate" in decision.safe_reason


def test_preflight_does_not_call_any_executor_or_authorizer():
    calls = []
    guard = ConnectionScopeGuard(
        _manager(),
        audit=lambda action, payload: calls.append((action, payload)),
    )
    decision = guard.evaluate(_request(), {"query": "hello"})
    assert decision.allowed_by_scope is True
    assert calls
    assert all(name == "connection_scope_preflight" for name, _ in calls)


def test_missing_scope_denies_before_central_permission_check():
    manager = _manager(
        scopes=("https://www.googleapis.com/auth/gmail.readonly",)
    )
    guard = ConnectionScopeGuard(manager)
    request = _request(all_of=("mail.send",), minimum_access=ScopeAccess.WRITE)
    decision = guard.evaluate(request, {"to": "student@example.com"})
    assert decision.decision is AccessDecision.DENY
    assert decision.reason_code == "required_scope_missing"
    assert decision.missing_all == ("mail.send",)


def test_read_scope_cannot_satisfy_write_minimum_access():
    guard = ConnectionScopeGuard(_manager())
    request = _request(
        all_of=("mail.read",),
        minimum_access=ScopeAccess.WRITE,
        permission="network",
    )
    decision = guard.evaluate(request, {"query": "hello"})
    assert decision.decision is AccessDecision.DENY
    assert "write" in decision.safe_reason.lower()


def test_write_scope_still_requires_the_existing_central_gate():
    manager = _manager(
        scopes=("https://www.googleapis.com/auth/gmail.send",)
    )
    guard = ConnectionScopeGuard(manager)
    request = _request(
        all_of=("mail.send",),
        minimum_access=ScopeAccess.WRITE,
        destructive=True,
    )
    decision = guard.evaluate(request, {"to": "friend@example.com", "body": "Hello"})
    assert decision.decision is AccessDecision.NEEDS_APPROVAL
    assert decision.central_approval_required is True


def test_admin_scope_is_not_automatically_allowed_by_scope_policy():
    manager = _manager(
        scopes=("https://www.googleapis.com/auth/drive",)
    )
    guard = ConnectionScopeGuard(manager)
    request = _request(
        all_of=("drive.delete",),
        minimum_access=ScopeAccess.ADMIN,
        action="delete_drive",
    )
    decision = guard.evaluate(request, {"file_id": "123"})
    assert decision.decision is AccessDecision.DENY


def test_privacy_mode_denies_cloud_actions():
    guard = ConnectionScopeGuard(_manager(), privacy_mode=lambda: True)
    decision = guard.evaluate(_request(), {"query": "hello"})
    assert decision.decision is AccessDecision.DENY
    assert decision.reason_code == "privacy_mode"


def test_privacy_mode_callback_failure_is_fail_closed():
    def fail():
        raise RuntimeError("privacy service unavailable")

    guard = ConnectionScopeGuard(_manager(), privacy_mode=fail)
    assert guard.evaluate(_request()).decision is AccessDecision.DENY


def test_untrusted_provider_is_denied():
    guard = ConnectionScopeGuard(
        _manager(),
        trusted_provider=lambda provider: False,
    )
    decision = guard.evaluate(_request())
    assert decision.decision is AccessDecision.DENY
    assert decision.reason_code == "provider_not_trusted"


def test_trust_callback_failure_is_fail_closed():
    guard = ConnectionScopeGuard(
        _manager(),
        trusted_provider=lambda _provider: (_ for _ in ()).throw(RuntimeError("no")),
    )
    assert guard.evaluate(_request()).decision is AccessDecision.DENY


def test_disconnected_connection_is_denied():
    manager = _manager()
    manager.revoke("google", "user@example.com")
    guard = ConnectionScopeGuard(manager)
    decision = guard.evaluate(_request())
    assert decision.decision is AccessDecision.DENY
    assert decision.reason_code == "connection_missing"


def test_missing_connection_is_denied_without_network_or_authorization():
    manager = ConnectionManager()
    guard = ConnectionScopeGuard(manager)
    decision = guard.evaluate(_request())
    assert decision.decision is AccessDecision.DENY
    assert decision.reason_code == "connection_missing"


def test_outbound_credential_payload_is_blocked():
    guard = ConnectionScopeGuard(_manager())
    secret = "ghp_" + "A" * 32
    with pytest.raises(ConnectionAccessError, match="credential guard"):
        guard.evaluate(_request(), {"query": "hello", "access_token": secret})


@pytest.mark.parametrize(
    "payload",
    [
        object(),
        {"value": float("nan")},
        {"value": {"nested": object()}},
        {"nested": {"api_key": "secret-value"}},
    ],
)
def test_invalid_or_sensitive_payloads_are_rejected(payload):
    guard = ConnectionScopeGuard(_manager())
    with pytest.raises(ConnectionAccessError):
        guard.evaluate(_request(), payload)


def test_outbound_payload_size_is_bounded():
    guard = ConnectionScopeGuard(_manager())
    with pytest.raises(ConnectionAccessError, match="128 KiB"):
        guard.evaluate(_request(), {"text": "x" * (128 * 1024)})


def test_request_requires_known_veio_permission():
    with pytest.raises(ConnectionAccessError, match="unknown"):
        _request(permission="root")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"provider": "../google"},
        {"action": "bad action"},
        {"description": "x" * 501},
        {"minimum_access": "write"},
        {"destructive": "yes"},
        {"risk": "extreme"},
    ],
)
def test_request_validation_rejects_invalid_values(kwargs):
    values = {
        "provider": "google",
        "account": "user@example.com",
        "action": "read",
        "description": "Read a message.",
        "permission": "network",
        "minimum_access": ScopeAccess.READ,
    }
    values.update(kwargs)
    with pytest.raises(ConnectionAccessError):
        ConnectionActionRequest(**values)


def test_account_fingerprint_hides_account_identifier_from_decision_and_audit():
    manager = _manager(account="private-user@example.test")
    audit = []
    guard = ConnectionScopeGuard(manager, audit=lambda name, item: audit.append(item))
    request = _request(account="private-user@example.test")
    decision = guard.evaluate(request)
    assert "private-user@example.test" not in repr(decision.to_dict())
    assert "private-user@example.test" not in repr(audit)
    assert len(decision.account_fingerprint) == 24


def test_request_digest_changes_when_payload_changes():
    guard = ConnectionScopeGuard(_manager())
    first = guard.evaluate(_request(), {"query": "math"})
    second = guard.evaluate(_request(), {"query": "physics"})
    assert first.request_digest != second.request_digest


def test_request_digest_does_not_contain_raw_payload_text():
    guard = ConnectionScopeGuard(_manager())
    decision = guard.evaluate(_request(), {"query": "very private search phrase"})
    assert "very private search phrase" not in repr(decision.to_dict())
    assert len(decision.request_digest) == 64


def test_last_decision_is_available_by_digest():
    guard = ConnectionScopeGuard(_manager())
    decision = guard.evaluate(_request(), {"query": "x"})
    assert guard.last_decision(decision.request_digest) == decision
    assert guard.last_decision("not-a-digest") is None


def test_require_scopes_returns_preflight_and_never_calls_execution():
    guard = ConnectionScopeGuard(_manager())
    decision = guard.require_scopes(_request(), {"query": "search"})
    assert decision.allowed_by_scope is True
    assert decision.central_approval_required is True


def test_require_scopes_raises_for_insufficient_scope():
    guard = ConnectionScopeGuard(_manager())
    request = _request(all_of=("mail.send",), minimum_access=ScopeAccess.WRITE)
    with pytest.raises(ConnectionAccessError, match="scope check denied"):
        guard.require_scopes(request, {"to": "x@example.com"})


def test_preflight_decision_cache_is_bounded():
    guard = ConnectionScopeGuard(_manager())
    for index in range(1005):
        guard.evaluate(_request(), {"query": f"q-{index}"})
    assert len(guard._last_decisions) == 1000


def test_permission_risk_and_destructive_metadata_affect_central_approval_flag():
    guard = ConnectionScopeGuard(_manager())
    low = guard.evaluate(_request(permission="fs_read"))
    high = guard.evaluate(_request(permission="network"))
    destructive = guard.evaluate(_request(permission="fs_read", destructive=True))
    assert low.central_approval_required is False
    assert high.central_approval_required is True
    assert destructive.central_approval_required is True


def test_provider_scope_snapshot_is_not_mutated_by_preflight():
    scopes = ("https://www.googleapis.com/auth/gmail.readonly",)
    manager = _manager(scopes=scopes)
    guard = ConnectionScopeGuard(manager)
    guard.evaluate(_request())
    assert manager.get("google", "user@example.com")["scopes"] == list(scopes)


def test_any_of_capability_requirement_allows_one_matching_scope():
    manager = _manager(
        scopes=("https://www.googleapis.com/auth/gmail.readonly",)
    )
    guard = ConnectionScopeGuard(manager)
    request = _request(all_of=(), any_of=("mail.search", "mail.draft"))
    decision = guard.evaluate(request)
    assert decision.allowed_by_scope is True
    assert decision.missing_any == ("mail.draft",)


def test_unknown_provider_scope_does_not_grant_capabilities():
    manager = _manager(scopes=("vendor.unknown_read",))
    guard = ConnectionScopeGuard(manager)
    request = _request(all_of=("mail.read",))
    assert guard.evaluate(request).decision is AccessDecision.DENY


def test_audit_failure_does_not_change_decision():
    def fail(*_args):
        raise RuntimeError("audit offline")

    guard = ConnectionScopeGuard(_manager(), audit=fail)
    assert guard.evaluate(_request()).decision is AccessDecision.NEEDS_APPROVAL


def test_connection_scope_guard_does_not_create_a_second_permission_manager():
    guard = ConnectionScopeGuard(_manager())
    assert not hasattr(guard, "permissions")
    assert not hasattr(guard, "execution_gate")


def test_admin_scope_is_denied_by_default_even_when_capability_exists():
    manager = _manager(
        scopes=("https://www.googleapis.com/auth/drive",)
    )
    guard = ConnectionScopeGuard(manager)
    request = _request(
        all_of=("drive.delete",),
        minimum_access=ScopeAccess.ADMIN,
        action="delete_drive",
    )
    decision = guard.evaluate(request, {"file_id": "123"})
    assert decision.decision is AccessDecision.DENY
    assert decision.reason_code == "scope_policy_denied"


def test_unknown_scope_requires_central_user_review():
    manager = _manager(scopes=("vendor.opaque.read",))
    guard = ConnectionScopeGuard(manager)
    request = _request(all_of=(), any_of=(), permission="fs_read")
    decision = guard.evaluate(request)
    assert decision.decision is AccessDecision.NEEDS_APPROVAL
    assert decision.central_approval_required is True
    assert "user review" in decision.safe_reason.lower()


def test_sensitive_review_scope_does_not_become_automatic_allow():
    manager = _manager(
        scopes=("https://www.googleapis.com/auth/gmail.send",)
    )
    guard = ConnectionScopeGuard(manager)
    request = _request(
        all_of=("mail.send",),
        minimum_access=ScopeAccess.WRITE,
        permission="fs_read",
    )
    decision = guard.evaluate(request)
    assert decision.decision is AccessDecision.NEEDS_APPROVAL
    assert decision.central_approval_required is True
