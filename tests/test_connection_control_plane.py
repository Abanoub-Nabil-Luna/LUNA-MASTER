# -*- coding: utf-8 -*-
"""Integration-level contract tests for the composed connection control plane."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from modules.integration.connection_access import AccessDecision, ConnectionActionRequest
from modules.integration.connection_control_plane import ConnectionControlPlane, ControlPlaneError
from modules.integration.connection_health import HealthStatus, ProbeStatus, ProbeResult
from modules.integration.connection_policy import ScopeAccess, ScopeDecision
from modules.integration.connection_usage import UsagePolicy
from modules.integration.connection_reconciler import OAuthObservation
from modules.integration.oauth_diagnostics import OAuthRecoveryAction, OAuthSessionState
from modules.integration.veio_connectors import ConnectionManager

NOW = datetime(2026, 12, 16, 12, 0, 0, tzinfo=timezone.utc)
GMAIL_READ = "https://www.googleapis.com/auth/gmail.readonly"


def _manager(provider="google", account="user@example.test", scopes=(GMAIL_READ,)):
    manager = ConnectionManager()
    manager.connect(provider=provider, account=account, scopes=scopes, token_ref="")
    return manager


def _request(
    *,
    provider="google",
    account="user@example.test",
    action="mail.read",
    permission="network",
    minimum_access=ScopeAccess.READ,
    all_of=("mail.read",),
    destructive=False,
):
    return ConnectionActionRequest(
        provider=provider,
        account=account,
        action=action,
        description="Read the selected mailbox item.",
        permission=permission,
        minimum_access=minimum_access,
        all_of=all_of,
        destructive=destructive,
        risk="low",
    )


def test_control_plane_requires_connection_manager():
    with pytest.raises(ControlPlaneError, match="ConnectionManager"):
        ConnectionControlPlane(None)


def test_control_plane_builds_all_policy_services_without_network_calls():
    plane = ConnectionControlPlane(ConnectionManager())
    snapshot = plane.snapshot()
    assert snapshot.connection_store_available is True
    assert snapshot.provider_count == 8
    assert snapshot.active_health_records == 0
    assert snapshot.pending_usage_reservations == 0


def test_scope_preflight_is_separate_from_central_permission_approval():
    plane = ConnectionControlPlane(_manager())
    decision = plane.evaluate_action(_request())
    assert decision.decision is AccessDecision.NEEDS_APPROVAL
    assert decision.central_approval_required is True
    reservation = plane.begin_action(_request(), central_approval_confirmed=False)
    assert reservation.allowed is False
    assert reservation.decision is AccessDecision.NEEDS_APPROVAL
    assert reservation.lease is None


def test_scope_preflight_denies_missing_connection():
    plane = ConnectionControlPlane(ConnectionManager())
    reservation = plane.begin_action(_request(), central_approval_confirmed=True)
    assert reservation.allowed is False
    assert reservation.decision is AccessDecision.DENY
    assert reservation.reason_code == "connection_missing"


def test_scope_preflight_denies_admin_scope_even_with_central_approval():
    manager = _manager(scopes=("https://www.googleapis.com/auth/drive",))
    plane = ConnectionControlPlane(manager)
    request = _request(
        action="drive.delete",
        all_of=("drive.delete",),
        minimum_access=ScopeAccess.ADMIN,
        destructive=True,
    )
    result = plane.begin_action(request, central_approval_confirmed=True)
    assert result.allowed is False
    assert result.access.decision is AccessDecision.DENY
    assert result.lease is None


def test_scope_preflight_blocks_privacy_mode_fail_closed():
    plane = ConnectionControlPlane(_manager(), privacy_mode=lambda: True)
    result = plane.evaluate_action(_request())
    assert result.decision is AccessDecision.DENY
    assert result.reason_code == "privacy_mode"


def test_scope_preflight_treats_privacy_callback_errors_as_private():
    def broken():
        raise RuntimeError("privacy state unavailable")
    plane = ConnectionControlPlane(_manager(), privacy_mode=broken)
    assert plane.evaluate_action(_request()).decision is AccessDecision.DENY


def test_untrusted_provider_callback_denies_connection_action():
    plane = ConnectionControlPlane(_manager(), trusted_provider=lambda _provider: False)
    result = plane.evaluate_action(_request())
    assert result.decision is AccessDecision.DENY
    assert result.reason_code == "provider_not_trusted"


def test_non_boolean_trust_callback_fails_closed():
    plane = ConnectionControlPlane(_manager(), trusted_provider=lambda _provider: "yes")
    assert plane.evaluate_action(_request()).decision is AccessDecision.DENY


def test_builtin_catalog_trusts_only_reviewed_registered_provider_names():
    plane = ConnectionControlPlane(_manager())
    assert plane._is_trusted("google") is True
    assert plane._is_trusted("linear") is True
    assert plane._is_trusted("unknown_vendor") is False


def test_builtin_mcp_protocol_entry_keeps_custom_servers_behind_central_gate():
    plane = ConnectionControlPlane(_manager(provider="mcp", account="custom_server", scopes=("opaque.scope",)))
    assert plane._is_trusted("mcp") is True
    result = plane.evaluate_action(ConnectionActionRequest(
        provider="mcp",
        account="custom_server",
        action="custom.read",
        description="Read from a custom MCP endpoint.",
        permission="network",
        minimum_access=ScopeAccess.READ,
        all_of=("unknown.read",),
    ))
    # The protocol itself is known, but unknown remote scopes do not satisfy
    # the per-action capability requirement.
    assert result.decision is AccessDecision.DENY


def test_allowed_action_reserves_usage_after_central_approval():
    plane = ConnectionControlPlane(_manager())
    result = plane.begin_action(_request(), central_approval_confirmed=True, units=2)
    assert result.allowed is True
    assert result.decision is AccessDecision.ALLOW
    assert result.lease is not None
    assert result.lease.units == 2
    assert plane.snapshot().pending_usage_reservations == 1


def test_action_success_settles_usage_reservation_exactly_once():
    plane = ConnectionControlPlane(_manager())
    result = plane.begin_action(_request(), central_approval_confirmed=True)
    assert result.lease is not None
    assert plane.settle_action(result.lease, success=True) is True
    assert plane.settle_action(result.lease, success=True) is False
    assert plane.snapshot().pending_usage_reservations == 0
    snapshot = plane.usage.snapshot("google", "user@example.test", "mail.read")
    assert snapshot.calls_succeeded == 1
    assert snapshot.calls_committed == 1


def test_action_failure_commits_usage_but_records_failure():
    plane = ConnectionControlPlane(_manager())
    result = plane.begin_action(_request(), central_approval_confirmed=True)
    assert result.lease is not None
    assert plane.settle_action(result.lease, success=False) is True
    snapshot = plane.usage.snapshot("google", "user@example.test", "mail.read")
    assert snapshot.calls_failed == 1
    assert snapshot.calls_succeeded == 0


def test_action_that_never_started_releases_usage_budget():
    plane = ConnectionControlPlane(_manager())
    result = plane.begin_action(_request(), central_approval_confirmed=True, units=3)
    assert result.lease is not None
    assert plane.release_action(result.lease) is True
    assert plane.release_action(result.lease) is False
    assert plane.snapshot().pending_usage_reservations == 0
    snapshot = plane.usage.snapshot("google", "user@example.test", "mail.read")
    assert snapshot.calls_committed == 0
    assert snapshot.calls_reserved == 1


def test_usage_budget_denial_prevents_action_reservation():
    plane = ConnectionControlPlane(_manager(), usage_policy=UsagePolicy(enabled=False))
    result = plane.begin_action(_request(), central_approval_confirmed=True)
    assert result.allowed is False
    assert result.reason_code == "usage_disabled"
    assert result.lease is None


def test_invalid_usage_units_are_rejected_before_reservation():
    plane = ConnectionControlPlane(_manager())
    with pytest.raises(ControlPlaneError, match="Usage reservation failed"):
        plane.begin_action(_request(), central_approval_confirmed=True, units=0)
    assert plane.snapshot().pending_usage_reservations == 0


def test_oauth_scope_assessment_is_available_before_consent():
    plane = ConnectionControlPlane(_manager())
    result = plane.assess_oauth_scopes("google", [GMAIL_READ])
    assert result.decision is ScopeDecision.ALLOW
    assert result.accepted == (GMAIL_READ,)


def test_oauth_scope_assessment_denies_administrative_scope_by_default():
    plane = ConnectionControlPlane(_manager())
    result = plane.assess_oauth_scopes(
        "google", ["https://www.googleapis.com/auth/drive"]
    )
    assert result.decision is ScopeDecision.DENY


def test_oauth_scope_assessment_honors_privacy_mode():
    plane = ConnectionControlPlane(_manager(), privacy_mode=lambda: True)
    result = plane.assess_oauth_scopes("google", [GMAIL_READ])
    assert result.decision is ScopeDecision.DENY


def test_oauth_scope_assessment_rejects_invalid_scope_input():
    plane = ConnectionControlPlane(_manager())
    with pytest.raises(ControlPlaneError, match="invalid"):
        plane.assess_oauth_scopes("google", ["bad scope"])


def test_explicit_health_probe_delegates_to_existing_client_callback():
    plane = ConnectionControlPlane(_manager())
    result = plane.health_check(
        "google", "user@example.test",
        lambda connection, timeout: ProbeResult(
            status=ProbeStatus.OK, tool_count=5, server_version="2.0"
        ),
    )
    assert result.status is HealthStatus.HEALTHY
    assert result.tool_count == 5
    assert plane.snapshot().active_health_records == 1


def test_health_check_requires_an_explicit_callback():
    plane = ConnectionControlPlane(_manager())
    with pytest.raises(ControlPlaneError, match="health check failed"):
        plane.health_check("google", "user@example.test", None)


def test_oauth_diagnosis_uses_metadata_only():
    plane = ConnectionControlPlane(_manager(), wall_clock=lambda: NOW)
    result = plane.diagnose_oauth(
        "google", "user@example.test",
        {
            "expires_at": (NOW + timedelta(hours=1)).isoformat(),
            "refresh_token_present": True,
            "scope": "mail.read",
        },
    )
    assert result.state is OAuthSessionState.READY
    assert result.action is OAuthRecoveryAction.NONE


def test_oauth_diagnosis_rejects_raw_token_payload():
    plane = ConnectionControlPlane(_manager(), wall_clock=lambda: NOW)
    with pytest.raises(ControlPlaneError, match="OAuth diagnosis failed"):
        plane.diagnose_oauth(
            "google", "user@example.test",
            {"access_token": "never-copy-this"},
        )


def test_oauth_failure_classification_exposes_retry_guidance():
    plane = ConnectionControlPlane(_manager())
    failure = plane.classify_oauth_failure(
        "rate_limited", http_status=429, retry_after_seconds=20
    )
    plan = plane.oauth_retries.plan(failure, attempt=1)
    assert plan.allowed is True
    assert plan.delay_seconds == 20


def test_reconciliation_plan_remains_dry_run_until_confirmed():
    manager = ConnectionManager()
    plane = ConnectionControlPlane(manager)
    plan = plane.plan_reconciliation([
        OAuthObservation(
            provider="mcp", account="notion", configured=True,
            session_saved=True, scopes=("read_content",),
        )
    ])
    assert manager.list() == []
    assert len(plan.actions) == 1
    with pytest.raises(ControlPlaneError, match="reconciliation failed"):
        plane.apply_reconciliation(plan, confirm_digest="wrong")
    assert manager.list() == []


def test_reconciliation_apply_requires_confirmation_and_changes_metadata_only():
    manager = ConnectionManager()
    plane = ConnectionControlPlane(manager)
    plan = plane.plan_reconciliation([
        OAuthObservation(
            provider="mcp", account="notion", configured=True,
            session_saved=True, scopes=("read_content",),
        )
    ])
    result = plane.apply_reconciliation(plan, confirm_digest=plan.digest)
    assert result.applied_count == 1
    row = manager.get("mcp", "notion")
    assert row["token_ref"] == ""
    assert row["scopes"] == ["read_content"]


def test_control_plane_snapshot_tracks_usage_and_health():
    plane = ConnectionControlPlane(_manager())
    action = plane.begin_action(_request(), central_approval_confirmed=True)
    plane.health_check(
        "google", "user@example.test",
        lambda *_: ProbeResult(status=ProbeStatus.OK),
    )
    snapshot = plane.snapshot()
    assert snapshot.pending_usage_reservations == 1
    assert snapshot.active_health_records == 1
    plane.release_action(action.lease)


def test_audit_receives_safe_decisions_without_raw_account_data():
    account = "private-user@example.test"
    audit = []
    plane = ConnectionControlPlane(
        _manager(account=account),
        audit=lambda event, payload: audit.append((event, payload)),
    )
    plane.begin_action(_request(account=account), central_approval_confirmed=False)
    assert audit
    assert account not in repr(audit)
    assert "access_token" not in repr(audit)


def test_control_plane_rejects_invalid_callback_arguments():
    with pytest.raises(ControlPlaneError, match="privacy_mode"):
        ConnectionControlPlane(_manager(), privacy_mode="yes")
    with pytest.raises(ControlPlaneError, match="audit"):
        ConnectionControlPlane(_manager(), audit=[])


def test_builtin_catalog_trusts_only_reviewed_registered_provider_names():
    plane = ConnectionControlPlane(_manager())
    assert plane._is_trusted("google") is True
    assert plane._is_trusted("linear") is True
    assert plane._is_trusted("unknown_vendor") is False


def test_builtin_mcp_protocol_entry_keeps_custom_servers_behind_central_gate():
    plane = ConnectionControlPlane(
        _manager(provider="mcp", account="custom_server", scopes=("opaque.scope",))
    )
    assert plane._is_trusted("mcp") is True
    request = ConnectionActionRequest(
        provider="mcp",
        account="custom_server",
        action="custom.read",
        description="Read from a custom MCP endpoint.",
        permission="network",
        minimum_access=ScopeAccess.READ,
        all_of=("unknown.read",),
    )
    result = plane.evaluate_action(request)
    # The protocol itself is known, but unknown remote scopes do not satisfy
    # the per-action capability requirement.
    assert result.decision is AccessDecision.DENY


def test_control_plane_exports_connection_metadata_without_vault_references():
    manager = _manager()
    plane = ConnectionControlPlane(manager)
    document = plane.export_connection_metadata_backup()
    assert document["record_count"] == 1
    assert "token_ref" not in repr(document)
    assert "vault://" not in repr(document)


def test_control_plane_backup_import_requires_preview_and_digest_confirmation():
    source = _manager()
    document = ConnectionControlPlane(source).export_connection_metadata_backup()
    destination = ConnectionManager()
    plane = ConnectionControlPlane(destination)
    plan = plane.preview_connection_metadata_import(document)
    assert destination.list() == []
    with pytest.raises(ControlPlaneError, match="backup import failed"):
        plane.apply_connection_metadata_import(plan, confirm_digest="bad")
    assert destination.list() == []


def test_control_plane_backup_import_keeps_restored_accounts_revoked():
    source = _manager()
    document = ConnectionControlPlane(source).export_connection_metadata_backup()
    destination = ConnectionManager()
    plane = ConnectionControlPlane(destination)
    plan = plane.preview_connection_metadata_import(document)
    result = plane.apply_connection_metadata_import(
        plan, confirm_digest=plan.plan_digest
    )
    assert result.imported_count == 1
    assert destination.get("google", "user@example.test") is None
    assert destination.list()[0]["status"] == "revoked"
    assert destination.list()[0]["token_ref"] == ""


def test_invalid_settlement_does_not_lose_the_original_usage_lease():
    from dataclasses import replace

    plane = ConnectionControlPlane(_manager())
    reservation = plane.begin_action(
        _request(), central_approval_confirmed=True
    )
    lease = reservation.lease
    assert lease is not None

    with pytest.raises(ControlPlaneError, match="Usage settlement failed"):
        plane.settle_action(lease, success=True, consumed_units=lease.units + 1)

    assert plane.snapshot().pending_usage_reservations == 1
    assert plane.settle_action(lease, success=True) is True
    assert plane.snapshot().pending_usage_reservations == 0


def test_forged_lease_cannot_cancel_or_commit_a_real_reservation():
    from dataclasses import replace

    plane = ConnectionControlPlane(_manager())
    reservation = plane.begin_action(
        _request(), central_approval_confirmed=True
    )
    lease = reservation.lease
    forged = replace(lease, units=lease.units + 1)

    assert plane.settle_action(forged, success=True) is False
    assert plane.release_action(forged) is False
    assert plane.snapshot().pending_usage_reservations == 1
    assert plane.release_action(lease) is True
    assert plane.snapshot().pending_usage_reservations == 0


def test_failed_release_keeps_real_lease_registered_for_retry():
    from dataclasses import replace

    plane = ConnectionControlPlane(_manager())
    reservation = plane.begin_action(
        _request(), central_approval_confirmed=True
    )
    lease = reservation.lease
    forged = replace(lease, account_fingerprint="0" * len(lease.account_fingerprint))

    assert plane.release_action(forged) is False
    assert plane.release_action(lease) is True
    assert plane.snapshot().pending_usage_reservations == 0


def test_control_plane_records_safe_audit_events_and_exposes_history(tmp_path):
    from modules.integration.connection_activity import ConnectionActivityLedger

    ledger = ConnectionActivityLedger(tmp_path / "activity.json")
    plane = ConnectionControlPlane(
        _manager(),
        privacy_mode=lambda: True,
        audit=lambda event, payload: ledger.append(event, payload),
        activity_ledger=ledger,
    )
    result = plane.begin_action(_request(), central_approval_confirmed=True)
    assert result.allowed is False
    verification = plane.verify_activity_history()
    assert verification.valid is True
    assert verification.event_count >= 1
    page = plane.query_activity(provider="google")
    assert page.total_matching >= 1
    assert all(row.provider == "google" for row in page.events)
    exported = plane.export_activity_history()
    assert exported["head_digest"] == verification.head_digest
    assert "user@example.test" not in repr(exported)
    snapshot = plane.snapshot()
    assert snapshot.activity_ledger_available is True
    assert snapshot.activity_chain_valid is True
    assert snapshot.activity_event_count == verification.event_count


def test_control_plane_activity_snapshot_reports_tampered_chain(tmp_path):
    import json
    from modules.integration.connection_activity import ConnectionActivityLedger

    path = tmp_path / "activity.json"
    ledger = ConnectionActivityLedger(path)
    ledger.append("connection_created", {"provider": "google"})
    document = json.loads(path.read_text(encoding="utf-8"))
    document["events"][0]["provider"] = "slack"
    path.write_text(json.dumps(document), encoding="utf-8")

    plane = ConnectionControlPlane(_manager(), activity_ledger=ledger)
    snapshot = plane.snapshot()
    assert snapshot.activity_ledger_available is True
    assert snapshot.activity_chain_valid is False
    assert snapshot.activity_event_count == 0


def test_control_plane_activity_methods_fail_when_ledger_is_not_configured():
    plane = ConnectionControlPlane(_manager())
    with pytest.raises(ControlPlaneError, match="not configured"):
        plane.verify_activity_history()
    with pytest.raises(ControlPlaneError, match="not configured"):
        plane.query_activity()
    with pytest.raises(ControlPlaneError, match="not configured"):
        plane.export_activity_history()


def test_control_plane_uses_persistent_store_when_path_is_supplied(tmp_path):
    from modules.integration.persistent_connection_usage import PersistentConnectionUsageLedger

    path = tmp_path / "usage.sqlite3"
    plane = ConnectionControlPlane(
        _manager(),
        usage_store_path=str(path),
        wall_clock=lambda: NOW,
    )
    assert isinstance(plane.usage, PersistentConnectionUsageLedger)
    assert path.is_file()


def test_control_plane_daily_quota_survives_restarting_the_control_plane(tmp_path):
    path = tmp_path / "usage.sqlite3"
    policy = UsagePolicy(daily_call_limit=1, burst_capacity=5)
    first = ConnectionControlPlane(
        _manager(),
        usage_policy=policy,
        usage_store_path=str(path),
        wall_clock=lambda: NOW,
    )
    result = first.begin_action(_request(), central_approval_confirmed=True)
    assert result.allowed is True
    assert first.settle_action(result.lease, success=True) is True

    reopened = ConnectionControlPlane(
        _manager(),
        usage_policy=policy,
        usage_store_path=str(path),
        wall_clock=lambda: NOW,
    )
    blocked = reopened.begin_action(_request(), central_approval_confirmed=True)
    assert blocked.allowed is False
    assert blocked.decision is AccessDecision.DENY
    assert blocked.reason_code == "usage_daily_limit"


def test_control_plane_can_recover_and_release_pending_lease_after_restart(tmp_path):
    path = tmp_path / "usage.sqlite3"
    first = ConnectionControlPlane(
        _manager(),
        usage_store_path=str(path),
        wall_clock=lambda: NOW,
    )
    reservation = first.begin_action(_request(), central_approval_confirmed=True)
    assert reservation.lease is not None

    reopened = ConnectionControlPlane(
        _manager(),
        usage_store_path=str(path),
        wall_clock=lambda: NOW,
    )
    pending = reopened.pending_usage_leases()
    assert pending == (reservation.lease,)
    assert reopened.release_action(pending[0]) is True
    assert reopened.pending_usage_leases() == ()


def test_control_plane_does_not_fall_back_when_persistent_usage_store_is_corrupt(tmp_path):
    path = tmp_path / "broken.sqlite3"
    path.write_bytes(b"not sqlite")
    with pytest.raises(Exception):
        ConnectionControlPlane(
            _manager(),
            usage_store_path=str(path),
            wall_clock=lambda: NOW,
        )


def test_in_memory_usage_mode_remains_available_for_unit_test_callers():
    from modules.integration.connection_usage import ConnectionUsageLedger
    from modules.integration.persistent_connection_usage import PersistentConnectionUsageLedger

    plane = ConnectionControlPlane(_manager())
    assert isinstance(plane.usage, ConnectionUsageLedger)
    assert not isinstance(plane.usage, PersistentConnectionUsageLedger)


def _lifecycle_provider():
    from modules.integration.provider_registry import (
        EndpointKind, ProviderAuthMode, ProviderEndpoint, ProviderFeature,
        ProviderManifest, ProviderRisk, ProviderTrust,
    )
    return ProviderManifest(
        provider_id="custom_docs",
        display_name="Custom Docs",
        category="productivity",
        auth_mode=ProviderAuthMode.MCP_OAUTH,
        trust=ProviderTrust.USER_DEFINED,
        risk=ProviderRisk.MEDIUM,
        endpoints=(ProviderEndpoint(
            key="mcp",
            url="https://docs.example.org/mcp",
            kind=EndpointKind.MCP,
        ),),
        features=(ProviderFeature.MCP, ProviderFeature.READ),
        description="User-installed documentation connector.",
        documentation_url="https://docs.example.org/",
        homepage_url="https://example.org/",
        enabled=True,
        requires_explicit_consent=True,
    )


def test_control_plane_pkce_flow_creates_pending_authorization_attempt():
    plane = ConnectionControlPlane(_manager())
    attempt, authorization_url = plane.begin_oauth_flow(
        provider="google",
        account_fingerprint="a" * 32,
        client_id="veio-desktop",
        authorization_endpoint="https://accounts.example.org/oauth/authorize",
        redirect_uri="http://127.0.0.1:8765/oauth/callback",
        scopes=(GMAIL_READ,),
    )
    from urllib.parse import parse_qs, urlsplit
    query = parse_qs(urlsplit(authorization_url).query)
    assert query["code_challenge_method"] == ["S256"]
    assert query["state"][0]
    assert plane.list_pending_oauth_flows() == (attempt,)


def test_control_plane_oauth_guard_blocks_admin_scopes_before_authorization():
    plane = ConnectionControlPlane(_manager())
    with pytest.raises(ControlPlaneError, match="denied"):
        plane.begin_oauth_flow(
            provider="google",
            account_fingerprint="a" * 32,
            client_id="veio-desktop",
            authorization_endpoint="https://accounts.example.org/oauth/authorize",
            redirect_uri="http://127.0.0.1:8765/oauth/callback",
            scopes=("https://www.googleapis.com/auth/drive",),
        )
    assert plane.list_pending_oauth_flows() == ()


def test_control_plane_oauth_callback_is_single_use():
    from urllib.parse import parse_qs, urlsplit

    plane = ConnectionControlPlane(_manager())
    attempt, authorization_url = plane.begin_oauth_flow(
        provider="google",
        account_fingerprint="a" * 32,
        client_id="veio-desktop",
        authorization_endpoint="https://accounts.example.org/oauth/authorize",
        redirect_uri="http://127.0.0.1:8765/oauth/callback",
        scopes=(GMAIL_READ,),
    )
    state = parse_qs(urlsplit(authorization_url).query)["state"][0]
    callback = "http://127.0.0.1:8765/oauth/callback?code=one-time-code&state=" + state
    first = plane.validate_oauth_callback(attempt.attempt_id, callback)
    assert first.status.value == "accepted"
    assert first.grant is not None
    second = plane.validate_oauth_callback(attempt.attempt_id, callback)
    assert second.reason_code == "callback_replayed"
    assert second.grant is None


def test_control_plane_can_cancel_oauth_flow():
    plane = ConnectionControlPlane(_manager())
    attempt, _url = plane.begin_oauth_flow(
        provider="google",
        account_fingerprint="a" * 32,
        client_id="veio-desktop",
        authorization_endpoint="https://accounts.example.org/oauth/authorize",
        redirect_uri="http://127.0.0.1:8765/oauth/callback",
        scopes=(GMAIL_READ,),
    )
    assert plane.cancel_oauth_flow(attempt.attempt_id) is True
    assert plane.list_pending_oauth_flows() == ()


def test_control_plane_provider_lifecycle_installs_only_untrusted_disabled_manifest():
    plane = ConnectionControlPlane(_manager())
    plan = plane.prepare_provider_install(_lifecycle_provider())
    assert plan.candidate_manifest.trust.value == "user_defined"
    assert plan.candidate_manifest.enabled is False
    result = plane.apply_provider_mutation(plan, confirm_digest=plan.plan_digest)
    assert result.applied is True
    installed = plane.provider_registry.resolve("custom_docs")
    assert installed is not None
    assert installed.enabled is False
    assert installed.trust.value == "user_defined"


def test_control_plane_persists_provider_lifecycle_mutations_with_compare_and_swap(tmp_path):
    from modules.integration.provider_catalog import build_builtin_provider_registry
    from modules.integration.provider_registry_store import ProviderRegistryStore

    path = tmp_path / "providers.json"
    store = ProviderRegistryStore(path)
    store.load_or_create(build_builtin_provider_registry())
    registry = store.load()
    plane = ConnectionControlPlane(
        _manager(),
        provider_registry=registry,
        provider_registry_store=store,
    )
    plan = plane.prepare_provider_install(_lifecycle_provider())
    plane.apply_provider_mutation(plan, confirm_digest=plan.plan_digest)
    assert ProviderRegistryStore(path).load().resolve("custom_docs") is not None


def test_control_plane_rejects_external_provider_store_drift_before_mutation(tmp_path):
    from modules.integration.provider_catalog import build_builtin_provider_registry
    from modules.integration.provider_registry import (
        ProviderAuthMode, ProviderManifest, ProviderRisk, ProviderTrust,
    )
    from modules.integration.provider_registry_store import ProviderRegistryStore

    path = tmp_path / "providers.json"
    store = ProviderRegistryStore(path)
    original = build_builtin_provider_registry()
    store.save(original)
    registry = store.load()
    plane = ConnectionControlPlane(
        _manager(), provider_registry=registry, provider_registry_store=store
    )
    plan = plane.prepare_provider_install(_lifecycle_provider())
    external = store.load()
    external.register(ProviderManifest(
        provider_id="external_change",
        display_name="External",
        category="tools",
        auth_mode=ProviderAuthMode.CUSTOM,
        trust=ProviderTrust.USER_DEFINED,
        risk=ProviderRisk.LOW,
        endpoints=(),
    ))
    store.save(external, expected_digest=original.snapshot().digest)
    with pytest.raises(ControlPlaneError, match="changed outside"):
        plane.apply_provider_mutation(plan, confirm_digest=plan.plan_digest)
    assert registry.resolve("custom_docs") is None


def test_control_plane_requires_explicit_revocation_before_provider_removal():
    manager = ConnectionManager()
    manager.connect(
        provider="custom_docs", account="workspace", scopes=(), token_ref=""
    )
    from modules.integration.provider_registry import ProviderRegistry

    registry = ProviderRegistry((_lifecycle_provider(),))
    plane = ConnectionControlPlane(manager, provider_registry=registry)
    plan = plane.prepare_provider_remove("custom_docs")
    with pytest.raises(ControlPlaneError, match="Provider mutation failed"):
        plane.apply_provider_mutation(plan, confirm_digest=plan.plan_digest)
    result = plane.apply_provider_mutation(
        plan, confirm_digest=plan.plan_digest, revoke_connections=True
    )
    assert result.revoked_connections == 1
    assert registry.resolve("custom_docs") is None
    assert manager.list("custom_docs")[0]["status"] == "revoked"


def test_desktop_policy_rejects_provider_mutations_when_persistent_store_is_unavailable():
    plane = ConnectionControlPlane(
        _manager(),
        require_provider_persistence=True,
    )
    plan = plane.prepare_provider_install(_lifecycle_provider())
    with pytest.raises(ControlPlaneError, match="persistence is unavailable"):
        plane.apply_provider_mutation(plan, confirm_digest=plan.plan_digest)
    assert plane.provider_registry.resolve("custom_docs") is None


def test_control_plane_requires_boolean_provider_persistence_policy():
    with pytest.raises(ControlPlaneError, match="require_provider_persistence"):
        ConnectionControlPlane(_manager(), require_provider_persistence="yes")


def test_control_plane_exposes_balanced_policy_profile_and_evaluation():
    plane = ConnectionControlPlane(_manager())
    profile = plane.active_policy_profile()
    assert profile.profile_id == "balanced"
    provider = plane.provider_registry.resolve("google")
    result = plane.evaluate_action_with_profile(_request(), provider)
    assert result.decision.value == "allow"
    assert result.central_approval_required is True
    assert len(result.profile_digest) == 64


def test_control_plane_profile_scope_policy_denies_write_and_admin_scopes():
    plane = ConnectionControlPlane(_manager())
    write = plane.evaluate_oauth_scopes_with_profile(
        "google", ("https://www.googleapis.com/auth/gmail.send",),
        provider_is_trusted=True,
    )
    admin = plane.evaluate_oauth_scopes_with_profile(
        "google", ("https://www.googleapis.com/auth/drive",),
        provider_is_trusted=True,
        profile_id="developer",
    )
    assert write.decision.value == "deny"
    assert admin.decision.value == "deny"


def test_control_plane_activates_profile_only_after_confirmation():
    plane = ConnectionControlPlane(_manager())
    plan = plane.prepare_policy_profile_activation("strict")
    with pytest.raises(ControlPlaneError, match="profile mutation failed"):
        plane.apply_policy_profile_change(plan, confirm_digest="wrong")
    assert plane.active_policy_profile().profile_id == "balanced"
    plane.apply_policy_profile_change(plan, confirm_digest=plan.plan_digest)
    assert plane.active_policy_profile().profile_id == "strict"


def test_control_plane_exports_and_imports_profile_catalogue():
    plane = ConnectionControlPlane(_manager())
    exported = plane.export_policy_profiles()
    other = ConnectionControlPlane(_manager())
    other.import_policy_profiles(exported)
    assert other.active_policy_profile().profile_id == "balanced"
    assert other.policy_profiles.catalog_digest() == plane.policy_profiles.catalog_digest()


def test_control_plane_rejects_tampered_policy_profile_catalogue():
    plane = ConnectionControlPlane(_manager())
    exported = plane.export_policy_profiles()
    exported["active_profile_id"] = "developer"
    with pytest.raises(ControlPlaneError, match="profile import failed"):
        plane.import_policy_profiles(exported)
    assert plane.active_policy_profile().profile_id == "balanced"


def test_control_plane_returns_policy_profile_usage_limits():
    plane = ConnectionControlPlane(_manager())
    usage = plane.policy_profile_usage()
    assert usage.daily_call_limit == plane.active_policy_profile().daily_call_limit
    assert usage.minute_call_limit == plane.active_policy_profile().minute_call_limit


def test_control_plane_persists_active_policy_profile_across_restarts(tmp_path):
    from modules.integration.integration_policy_profile_store import ConnectionPolicyProfileStore

    path = tmp_path / "profiles.json"
    store = ConnectionPolicyProfileStore(path)
    from modules.integration.integration_policy_profiles import ConnectionPolicyProfileManager
    store.load_or_create(ConnectionPolicyProfileManager())

    first = ConnectionControlPlane(
        _manager(),
        policy_profile_store=store,
        require_policy_profile_persistence=True,
    )
    plan = first.prepare_policy_profile_activation("strict")
    first.apply_policy_profile_change(plan, confirm_digest=plan.plan_digest)
    assert first.active_policy_profile().profile_id == "strict"

    reopened = ConnectionControlPlane(
        _manager(),
        policy_profile_store=ConnectionPolicyProfileStore(path),
        require_policy_profile_persistence=True,
    )
    assert reopened.active_policy_profile().profile_id == "strict"


def test_control_plane_policy_profile_mutation_fails_closed_without_required_store():
    with pytest.raises(ControlPlaneError, match="persistent policy profile store"):
        ConnectionControlPlane(
            _manager(),
            require_policy_profile_persistence=True,
        )


def test_control_plane_rejects_policy_profile_store_drift_before_mutation(tmp_path):
    from modules.integration.integration_policy_profile_store import ConnectionPolicyProfileStore
    from modules.integration.integration_policy_profiles import ConnectionPolicyProfileManager

    path = tmp_path / "profiles.json"
    store = ConnectionPolicyProfileStore(path)
    store.load_or_create(ConnectionPolicyProfileManager())
    plane = ConnectionControlPlane(
        _manager(),
        policy_profile_store=store,
        require_policy_profile_persistence=True,
    )
    plan = plane.prepare_policy_profile_activation("strict")

    external = ConnectionPolicyProfileManager()
    store.load_into(external)
    another = external.prepare_activate("developer")
    external.apply(another, confirm_digest=another.plan_digest)
    store.save(external, expected_digest=store.digest())

    with pytest.raises(ControlPlaneError, match="changed outside VEIO"):
        plane.apply_policy_profile_change(plan, confirm_digest=plan.plan_digest)
    assert plane.active_policy_profile().profile_id == "balanced"


def test_profiled_action_requires_active_profile_approval_before_quota_reservation():
    plane = ConnectionControlPlane(_manager())
    result = plane.begin_profiled_action(
        _request(),
        central_approval_confirmed=False,
    )
    assert result.allowed is False
    assert result.decision is AccessDecision.NEEDS_APPROVAL
    assert result.reason_code == "profile_policy_review_required"
    assert result.lease is None
    assert plane.snapshot().pending_usage_reservations == 0


def test_profiled_read_action_passes_profile_then_existing_scope_and_usage_guards():
    plane = ConnectionControlPlane(_manager())
    result = plane.begin_profiled_action(
        _request(),
        central_approval_confirmed=True,
    )
    assert result.allowed is True
    assert result.lease is not None
    assert plane.settle_action(result.lease, success=True) is True


def test_profiled_write_action_is_denied_by_balanced_profile_before_quota():
    plane = ConnectionControlPlane(_manager())
    write = _request(action="mail.send")
    result = plane.begin_profiled_action(
        write,
        central_approval_confirmed=True,
    )
    assert result.allowed is False
    assert result.decision is AccessDecision.DENY
    assert result.reason_code == "profile_policy_denied"
    assert result.lease is None
    assert plane.snapshot().pending_usage_reservations == 0


def test_strict_profile_denies_high_risk_provider_before_scope_execution():
    plane = ConnectionControlPlane(_manager())
    activate = plane.prepare_policy_profile_activation("strict")
    plane.apply_policy_profile_change(activate, confirm_digest=activate.plan_digest)
    result = plane.begin_profiled_action(
        _request(),
        central_approval_confirmed=True,
    )
    assert result.allowed is False
    assert result.reason_code == "profile_policy_denied"
    assert result.lease is None


def test_profiled_oauth_flow_denies_write_scope_before_creating_attempt():
    plane = ConnectionControlPlane(_manager())
    with pytest.raises(ControlPlaneError, match="active policy profile"):
        plane.begin_oauth_flow(
            provider="google",
            account_fingerprint="a" * 32,
            client_id="veio-desktop",
            authorization_endpoint="https://accounts.example.org/oauth/authorize",
            redirect_uri="http://127.0.0.1:8765/oauth/callback",
            scopes=("https://www.googleapis.com/auth/gmail.send",),
        )
    assert plane.list_pending_oauth_flows() == ()


def test_developer_profile_requires_explicit_review_for_unknown_oauth_scopes():
    plane = ConnectionControlPlane(_manager())
    activate = plane.prepare_policy_profile_activation("developer")
    plane.apply_policy_profile_change(activate, confirm_digest=activate.plan_digest)
    args = {
        "provider": "google",
        "account_fingerprint": "a" * 32,
        "client_id": "veio-desktop",
        "authorization_endpoint": "https://accounts.example.org/oauth/authorize",
        "redirect_uri": "http://127.0.0.1:8765/oauth/callback",
        "scopes": ("vendor.custom.read",),
    }
    with pytest.raises(ControlPlaneError, match="policy-profile review"):
        plane.begin_oauth_flow(**args)
    assert plane.list_pending_oauth_flows() == ()
    attempt, _url = plane.begin_oauth_flow(
        **args,
        profile_review_confirmed=True,
    )
    assert attempt.provider == "google"
    assert len(plane.list_pending_oauth_flows()) == 1


def test_profile_review_confirmation_must_be_a_boolean():
    plane = ConnectionControlPlane(_manager())
    with pytest.raises(ControlPlaneError, match="must be boolean"):
        plane.begin_oauth_flow(
            provider="google",
            account_fingerprint="a" * 32,
            client_id="veio-desktop",
            authorization_endpoint="https://accounts.example.org/oauth/authorize",
            redirect_uri="http://127.0.0.1:8765/oauth/callback",
            scopes=(GMAIL_READ,),
            profile_review_confirmed="yes",
        )
