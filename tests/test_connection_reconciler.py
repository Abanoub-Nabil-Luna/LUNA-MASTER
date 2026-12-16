# -*- coding: utf-8 -*-
"""Dry-run, drift detection and explicit-confirmation tests for OAuth reconciliation."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from modules.integration.connection_reconciler import (
    ConnectionReconciler,
    OAuthObservation,
    ReconciliationActionKind,
    ReconciliationError,
)
from modules.integration.veio_connectors import ConnectionManager


class _Clock:
    def __init__(self, value=None):
        self.value = value or datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def _manager(*records):
    manager = ConnectionManager()
    for provider, account, status, scopes in records:
        if status == "connected":
            manager.connect(
                provider=provider,
                account=account,
                scopes=scopes,
                token_ref="",
            )
        elif status == "revoked":
            manager.connect(
                provider=provider,
                account=account,
                scopes=scopes,
                token_ref="",
            )
            manager.revoke(provider, account, reason="test")
    return manager


def _observation(account, *, session=True, scopes=("read",), configured=True):
    return OAuthObservation(
        provider="mcp",
        account=account,
        configured=configured,
        session_saved=session,
        scopes=tuple(scopes) if session else (),
    )


def test_build_plan_is_dry_run_and_does_not_mutate_manager():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([_observation("notion")])

    assert len(plan.actions) == 1
    assert plan.actions[0].kind is ReconciliationActionKind.ADD_CONNECTION
    assert manager.list() == []


def test_add_plan_requires_exact_digest_confirmation():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([_observation("notion")])

    with pytest.raises(ReconciliationError, match="confirmation digest"):
        reconciler.apply(plan, confirm_digest="wrong")

    assert manager.list() == []


def test_add_plan_persists_metadata_after_confirmation():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([_observation("notion", scopes=("read", "write"))])
    result = reconciler.apply(plan, confirm_digest=plan.digest)

    assert result.applied_count == 1
    row = manager.get("mcp", "notion")
    assert row["status"] == "connected"
    assert row["scopes"] == ["read", "write"]
    assert row["token_ref"] == ""


def test_existing_session_with_matching_metadata_produces_empty_plan():
    manager = _manager(("mcp", "notion", "connected", ("read",)))
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([_observation("notion", scopes=("read",))])
    assert plan.actions == ()


def test_scope_drift_creates_update_plan():
    manager = _manager(("mcp", "notion", "connected", ("read",)))
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([
        _observation("notion", scopes=("read", "search"))
    ])

    assert len(plan.actions) == 1
    assert plan.actions[0].kind is ReconciliationActionKind.UPDATE_SCOPES
    result = reconciler.apply(plan, confirm_digest=plan.digest)
    assert result.applied_count == 1
    assert manager.get("mcp", "notion")["scopes"] == ["read", "search"]


def test_missing_oauth_session_revokes_only_metadata():
    manager = _manager(("mcp", "notion", "connected", ("read",)))
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([
        _observation("notion", session=False, scopes=())
    ])

    assert plan.actions[0].kind is ReconciliationActionKind.REVOKE_STALE
    result = reconciler.apply(plan, confirm_digest=plan.digest)
    assert result.applied_count == 1
    assert manager.get("mcp", "notion") is None
    assert manager.list()[0]["status"] == "revoked"


def test_missing_server_configuration_revokes_orphan_metadata():
    manager = _manager(("mcp", "removed_server", "connected", ("read",)))
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([])

    assert len(plan.actions) == 1
    assert plan.actions[0].kind is ReconciliationActionKind.REVOKE_ORPHAN
    result = reconciler.apply(plan, confirm_digest=plan.digest)
    assert result.applied_count == 1
    assert manager.list()[0]["status"] == "revoked"


def test_incomplete_oauth_client_configuration_revokes_existing_metadata():
    manager = _manager(("mcp", "broken", "connected", ("read",)))
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([
        _observation("broken", session=False, configured=False)
    ])
    assert plan.actions[0].kind is ReconciliationActionKind.REVOKE_STALE
    result = reconciler.apply(plan, confirm_digest=plan.digest)
    assert result.applied_count == 1
    assert manager.list()[0]["status"] == "revoked"


def test_observation_without_session_ignores_configured_scope_catalog():
    row = {
        "name": "notion",
        "provider": "mcp",
        "configured": True,
        "oauth_session_saved": False,
        "oauth_scope": "read_content update_content",
    }
    observation = OAuthObservation.from_mapping(row)
    assert observation.session_saved is False
    assert observation.scopes == ()


def test_observation_with_session_restores_only_configured_scopes():
    row = {
        "name": "notion",
        "provider": "mcp",
        "configured": True,
        "oauth_session_saved": True,
        "oauth_scope": "read_content update_content",
    }
    observation = OAuthObservation.from_mapping(row)
    assert observation.scopes == ("read_content", "update_content")


def test_plan_is_stale_when_connection_metadata_changes_before_apply():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([_observation("notion")])
    manager.connect(provider="mcp", account="another", scopes=(), token_ref="")

    with pytest.raises(ReconciliationError, match="changed after the plan"):
        reconciler.apply(plan, confirm_digest=plan.digest)


def test_plan_expires_after_configured_ttl():
    clock = _Clock()
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(
        manager, clock=clock, plan_ttl_seconds=30
    )
    plan = reconciler.build_plan([_observation("notion")])
    clock.advance(31)

    with pytest.raises(ReconciliationError, match="expired"):
        reconciler.apply(plan, confirm_digest=plan.digest)


def test_plan_rejects_future_timestamp():
    now = _Clock()
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager, clock=now)
    plan = reconciler.build_plan([_observation("notion")])
    future = replace(
        plan,
        created_at=(now.value + timedelta(hours=1)).isoformat(),
    )
    with pytest.raises(ReconciliationError):
        reconciler.apply(future, confirm_digest=future.digest)


def test_plan_digest_detects_content_tampering():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([_observation("notion")])
    tampered = replace(plan, observations_count=plan.observations_count + 1)

    with pytest.raises(ReconciliationError, match="content was changed"):
        reconciler.apply(tampered, confirm_digest=tampered.digest)


def test_duplicate_observations_are_rejected():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    with pytest.raises(ReconciliationError, match="duplicate"):
        reconciler.build_plan([
            _observation("notion"),
            _observation("notion"),
        ])


@pytest.mark.parametrize(
    "row",
    [
        None,
        [],
        {"name": "notion", "configured": "yes", "session_saved": True, "scopes": "read"},
        {"name": "../secrets", "configured": True, "session_saved": True, "scopes": "read"},
        {"name": "notion", "configured": True, "session_saved": False, "scopes": ["read"]},
    ],
)
def test_invalid_observation_mappings_are_rejected(row):
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    with pytest.raises(ReconciliationError):
        reconciler.build_plan([row])


def test_plan_builder_rejects_more_than_maximum_observations():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    rows = [_observation(f"server-{index}") for index in range(501)]
    with pytest.raises(ReconciliationError, match="too many"):
        reconciler.build_plan(rows)


def test_reconciler_rejects_empty_or_invalid_plan_ttl():
    with pytest.raises(ReconciliationError):
        ConnectionReconciler(ConnectionManager(), plan_ttl_seconds=0)


def test_preview_is_ui_ready_and_explicitly_says_metadata_only():
    preview = ConnectionReconciler(ConnectionManager()).preview([
        _observation("notion")
    ])
    assert preview["change_count"] == 1
    assert preview["requires_confirmation"] is True
    assert "metadata only" in preview["warning"]


def test_apply_is_idempotent_when_plan_has_no_actions():
    manager = _manager(("mcp", "notion", "connected", ("read",)))
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([_observation("notion", scopes=("read",))])
    assert plan.actions == ()
    result = reconciler.apply(plan, confirm_digest=plan.digest)
    assert result.applied_count == 0
    assert result.skipped_count == 0


def test_reconciler_does_not_delete_or_clear_provider_sessions():
    manager = _manager(("mcp", "notion", "connected", ("read",)))
    cleared = []

    class _NoDeleteManager:
        def list(self):
            return manager.list()

        def connect(self, **kwargs):
            return manager.connect(**kwargs)

        def revoke(self, *args, **kwargs):
            return manager.revoke(*args, **kwargs)

        def clear_oauth_credentials(self, *_args):
            cleared.append(True)

    reconciler = ConnectionReconciler(_NoDeleteManager())
    plan = reconciler.build_plan([])
    reconciler.apply(plan, confirm_digest=plan.digest)
    assert cleared == []
    assert manager.list()[0]["status"] == "revoked"


def test_result_contains_applied_count_and_final_state_digest():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    plan = reconciler.build_plan([_observation("notion")])
    result = reconciler.apply(plan, confirm_digest=plan.digest)
    data = result.to_dict()
    assert data["applied_count"] == 1
    assert data["plan_digest"] == plan.digest
    assert len(data["final_state_digest"]) == 64


def test_action_reason_is_safe_for_display_and_has_no_raw_secret():
    secret = "ghp_" + "A" * 32
    manager = _manager(("mcp", "notion", "connected", ("read",)))
    reconciler = ConnectionReconciler(manager)
    observation = _observation("notion", session=False)
    plan = reconciler.build_plan([observation])
    assert secret not in repr(plan.to_dict())


def test_plan_digest_is_stable_for_same_state_and_observation():
    fixed = _Clock()
    manager = ConnectionManager()
    first = ConnectionReconciler(manager, clock=fixed)
    second = ConnectionReconciler(manager, clock=fixed)
    a = first.build_plan([_observation("notion")])
    b = second.build_plan([_observation("notion")])
    assert a.digest == b.digest


def test_current_store_malformed_rows_fail_closed():
    class _BrokenManager:
        def list(self):
            return [{"provider": "mcp", "account": "x", "status": "mystery", "scopes": []}]

    reconciler = ConnectionReconciler(_BrokenManager())
    with pytest.raises(ReconciliationError):
        reconciler.build_plan([])


def test_observation_rejects_raw_oauth_credential_fields():
    manager = ConnectionManager()
    reconciler = ConnectionReconciler(manager)
    with pytest.raises(ReconciliationError, match="credential values"):
        reconciler.build_plan([{
            "name": "notion",
            "configured": True,
            "oauth_session_saved": True,
            "oauth_scope": "read_content",
            "access_token": "raw-token-must-not-enter-plan",
        }])


def test_orphan_plan_does_not_include_personal_account_in_audit_payload():
    account = "private-user@example.test"
    manager = _manager(("mcp", account, "connected", ("read",)))
    plan = ConnectionReconciler(manager).build_plan([])
    assert account not in repr(plan.to_dict())
    assert plan.actions[0].kind is ReconciliationActionKind.REVOKE_ORPHAN
