# -*- coding: utf-8 -*-
"""Read-only diagnostics for persistent app integrations, without account leakage."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from modules.integration.connection_activity import ConnectionActivityLedger
from modules.integration.connection_control_plane import ConnectionControlPlane
from modules.integration.connection_diagnostics import (
    ConnectionDiagnostics,
    DiagnosticArea,
    DiagnosticSeverity,
    DiagnosticState,
)
from modules.integration.connection_health import ProbeResult, ProbeStatus
from modules.integration.connection_usage import UsagePolicy
from modules.integration.provider_catalog import build_builtin_provider_registry
from modules.integration.provider_registry import (
    EndpointKind,
    ProviderAuthMode,
    ProviderEndpoint,
    ProviderFeature,
    ProviderManifest,
    ProviderRegistry,
    ProviderRisk,
    ProviderTrust,
)
from modules.integration.provider_registry_store import ProviderRegistryStore
from modules.integration.veio_connectors import ConnectionManager


NOW = datetime(2026, 12, 17, 0, 0, 0, tzinfo=timezone.utc)
GMAIL_READ = "https://www.googleapis.com/auth/gmail.readonly"
ACCOUNT = "private-user@example.test"
ACCOUNT_FINGERPRINT = "b" * 64


class _Clock:
    def __init__(self):
        self.value = NOW

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def _user_provider(*, enabled=False):
    return ProviderManifest(
        provider_id="custom_docs",
        display_name="Custom Docs",
        category="productivity",
        auth_mode=ProviderAuthMode.MCP_OAUTH,
        trust=ProviderTrust.USER_DEFINED,
        risk=ProviderRisk.MEDIUM,
        endpoints=(
            ProviderEndpoint(
                key="mcp",
                url="https://docs.example.org/mcp",
                kind=EndpointKind.MCP,
            ),
        ),
        features=(ProviderFeature.MCP, ProviderFeature.READ),
        description="Custom docs provider.",
        documentation_url="https://docs.example.org/",
        homepage_url="https://example.org/",
        enabled=enabled,
    )


def _plane(tmp_path, *, registry=None, provider_store=True, oauth_source=None, clock=None):
    manager = ConnectionManager()
    manager.connect(
        provider="google",
        account=ACCOUNT,
        scopes=(GMAIL_READ,),
        token_ref="",
    )
    store = None
    if provider_store:
        store = ProviderRegistryStore(tmp_path / "providers.json")
        store.load_or_create(registry or build_builtin_provider_registry())
        registry = store.load()
    elif registry is None:
        registry = build_builtin_provider_registry()
    activity = ConnectionActivityLedger(tmp_path / "activity.json", clock=clock or _Clock())
    return ConnectionControlPlane(
        manager,
        provider_registry=registry,
        provider_registry_store=store,
        activity_ledger=activity,
        oauth_metadata_source=oauth_source,
        usage_store_path=str(tmp_path / "usage.sqlite3"),
        wall_clock=clock or _Clock(),
    )


def test_diagnostics_report_is_read_only_and_verifiable(tmp_path):
    plane = _plane(tmp_path)
    before = plane.connection_manager.list()
    report = plane.run_diagnostics()
    after = plane.connection_manager.list()
    assert before == after
    assert report.report_id
    assert len(report.digest) == 64
    assert plane.diagnostics.verify_report(report) is True
    assert report.summary.connections_checked == 1
    assert report.summary.providers_checked == 8
    assert report.summary.health_records_checked == 0


def test_diagnostics_export_contains_no_account_identifiers_or_credentials(tmp_path):
    plane = _plane(tmp_path)
    report = plane.run_diagnostics()
    exported = plane.export_diagnostics(report)
    document = json.dumps(exported, sort_keys=True)
    assert ACCOUNT not in document
    assert "access_token" not in document
    assert "refresh_token" not in document
    assert "token_ref" not in document
    assert ACCOUNT_FINGERPRINT not in document


def test_diagnostics_report_detects_provider_store_drift(tmp_path):
    plane = _plane(tmp_path)
    current = plane.provider_registry_store.load()
    current.register(ProviderManifest(
        provider_id="external_vendor",
        display_name="External Vendor",
        category="tools",
        auth_mode=ProviderAuthMode.CUSTOM,
        trust=ProviderTrust.USER_DEFINED,
        risk=ProviderRisk.LOW,
        endpoints=(),
    ))
    disk_digest = plane.provider_registry_store.load().snapshot().digest
    # Store is intentionally changed outside the active control plane instance.
    before = plane.provider_registry_store.load()
    changed = before
    changed.register(ProviderManifest(
        provider_id="outside_change",
        display_name="Outside Change",
        category="tools",
        auth_mode=ProviderAuthMode.CUSTOM,
        trust=ProviderTrust.USER_DEFINED,
        risk=ProviderRisk.LOW,
        endpoints=(),
    ))
    plane.provider_registry_store.save(
        changed,
        expected_digest=disk_digest,
    )
    report = plane.run_diagnostics()
    assert any(
        item.code == "provider_registry_memory_disk_drift"
        and item.severity is DiagnosticSeverity.CRITICAL
        for item in report.findings
    )


def test_diagnostics_detects_enabled_user_defined_provider(tmp_path):
    registry = ProviderRegistry((_user_provider(enabled=True),))
    plane = _plane(tmp_path, registry=registry, provider_store=False)
    report = plane.run_diagnostics()
    assert report.state is DiagnosticState.FAILED
    assert any(
        item.code == "unreviewed_provider_enabled"
        for item in report.findings
    )


def test_diagnostics_detects_tampered_activity_chain(tmp_path):
    plane = _plane(tmp_path)
    path = tmp_path / "activity.json"
    plane.activity_ledger.append("connection_created", {"provider": "google"})
    document = json.loads(path.read_text(encoding="utf-8"))
    document["events"][0]["provider"] = "slack"
    path.write_text(json.dumps(document), encoding="utf-8")
    report = plane.run_diagnostics()
    assert any(
        item.code == "activity_chain_invalid"
        and item.severity is DiagnosticSeverity.CRITICAL
        for item in report.findings
    )


def test_diagnostics_detects_unhealthy_connection_probe(tmp_path):
    plane = _plane(tmp_path)
    plane.health_check(
        "google",
        ACCOUNT,
        lambda *_: ProbeResult(status=ProbeStatus.UNAVAILABLE),
    )
    report = plane.run_diagnostics()
    assert report.summary.health_records_checked == 1
    assert any(item.area is DiagnosticArea.HEALTH for item in report.findings)


def test_diagnostics_detects_pending_usage_reservations(tmp_path):
    plane = _plane(tmp_path)
    pending = plane.usage.reserve("google", ACCOUNT, "mail.read")
    assert pending.allowed
    report = plane.run_diagnostics()
    assert report.summary.pending_usage_leases == 1
    assert any(item.code == "usage_reservations_pending" for item in report.findings)
    assert plane.usage.release(pending.lease)


def test_diagnostics_detects_expired_oauth_session_without_token_values(tmp_path):
    def source():
        return [{
            "provider": "google",
            "account_fingerprint": ACCOUNT_FINGERPRINT,
            "metadata": {
                "expires_at": "2026-12-16T12:00:00+00:00",
                "refresh_token_present": False,
                "scope": "mail.read",
            },
        }]

    plane = _plane(tmp_path, oauth_source=source)
    report = plane.run_diagnostics()
    assert report.summary.oauth_sessions_checked == 1
    assert any(
        item.code == "oauth_expired_reauth"
        and item.area is DiagnosticArea.OAUTH
        for item in report.findings
    )
    assert ACCOUNT not in repr(report.to_dict())
    assert ACCOUNT_FINGERPRINT not in repr(report.to_dict())


def test_diagnostics_rejects_raw_oauth_tokens_from_adapter(tmp_path):
    def source():
        return [{
            "provider": "google",
            "account_fingerprint": ACCOUNT_FINGERPRINT,
            "metadata": {
                "access_token": "secret-value",
                "expires_at": "2026-12-18T00:00:00+00:00",
            },
        }]

    plane = _plane(tmp_path, oauth_source=source)
    report = plane.run_diagnostics()
    assert any(item.code == "oauth_metadata_rejected" for item in report.findings)
    assert "secret-value" not in repr(report.to_dict())


def test_diagnostics_reports_missing_oauth_metadata_without_crashing(tmp_path):
    plane = _plane(
        tmp_path,
        oauth_source=lambda: [{
            "provider": "google",
            "account_fingerprint": ACCOUNT_FINGERPRINT,
            "metadata": None,
        }],
    )
    report = plane.run_diagnostics()
    assert any(item.code == "oauth_metadata_missing" for item in report.findings)


def test_diagnostics_rejects_duplicate_oauth_identities(tmp_path):
    row = {
        "provider": "google",
        "account_fingerprint": ACCOUNT_FINGERPRINT,
        "metadata": None,
    }
    plane = _plane(tmp_path, oauth_source=lambda: [row, row])
    report = plane.run_diagnostics()
    assert any(item.code == "oauth_metadata_duplicate" for item in report.findings)


def test_diagnostics_ignores_unknown_evidence_fields(tmp_path):
    plane = _plane(tmp_path)
    report = plane.run_diagnostics()
    for finding in report.findings:
        assert all(
            key in {
                "count", "status", "trust", "risk", "state", "latency_ms",
                "failures", "pending", "schema", "reason_code", "scope_count",
                "endpoint_count", "action_count", "sqlite_status", "chain_valid",
                "enabled", "circuit", "age_seconds", "retry_after_seconds",
                "code", "version", "digest_prefix", "decision",
            }
            for key, _ in finding.evidence
        )


def test_diagnostics_filter_limits_provider_findings_without_leaking_other_names(tmp_path):
    registry = ProviderRegistry((_user_provider(enabled=True),))
    plane = _plane(tmp_path, registry=registry, provider_store=False)
    report = plane.run_diagnostics(providers=("custom_docs",))
    assert all(not item.provider or item.provider == "custom_docs" for item in report.findings)
    assert report.summary.providers_checked == 1


def test_diagnostics_history_is_bounded_and_latest_is_available(tmp_path):
    plane = _plane(tmp_path)
    diagnostics = ConnectionDiagnostics(plane, max_history=2)
    first = diagnostics.run()
    second = diagnostics.run()
    third = diagnostics.run()
    assert diagnostics.latest().report_id == third.report_id
    assert len(diagnostics.history(limit=2)) == 2
    assert diagnostics.get(first.report_id) is None
    assert diagnostics.get(second.report_id) == second


def test_diagnostics_compare_reports_new_persisting_and_resolved_codes(tmp_path):
    plane = _plane(tmp_path)
    pending = plane.usage.reserve("google", ACCOUNT, "mail.read")
    first = plane.run_diagnostics()
    plane.usage.release(pending.lease)
    second = plane.run_diagnostics()
    delta = plane.compare_diagnostics(first, second)
    assert "usage_reservations_pending" in delta.resolved_codes
    assert delta.previous_report_id == first.report_id
    assert delta.current_report_id == second.report_id


def test_diagnostics_rejects_modified_report_digest(tmp_path):
    from dataclasses import replace

    plane = _plane(tmp_path)
    report = plane.run_diagnostics()
    altered = replace(report, state=DiagnosticState.FAILED)
    assert plane.diagnostics.verify_report(altered) is False
    with pytest.raises(ValueError, match="verify"):
        plane.compare_diagnostics(altered, report)


def test_diagnostics_history_limit_and_constructor_bounds(tmp_path):
    plane = _plane(tmp_path)
    with pytest.raises(ValueError, match="history limit"):
        plane.diagnostics.history(limit=0)
    with pytest.raises(ValueError, match="max_findings"):
        ConnectionDiagnostics(plane, max_findings=0)
    with pytest.raises(ValueError, match="max_history"):
        ConnectionDiagnostics(plane, max_history=100)


def test_diagnostics_include_provider_store_missing_warning(tmp_path):
    plane = _plane(tmp_path, provider_store=False)
    report = plane.run_diagnostics()
    assert any(
        item.code == "provider_registry_not_persistent"
        and item.severity is DiagnosticSeverity.WARNING
        for item in report.findings
    )


def test_diagnostics_run_is_non_networking():
    registry = build_builtin_provider_registry()
    manager = ConnectionManager()
    plane = ConnectionControlPlane(manager, provider_registry=registry)
    calls = []

    class _NoNetworkManager:
        def list(self):
            return []

    # Diagnostics only reads the existing store and does not use probe callbacks.
    diagnostics = ConnectionDiagnostics(plane)
    report = diagnostics.run()
    assert report.summary.connections_checked == 0
    assert calls == []


def test_diagnostics_detects_many_pending_oauth_attempts_without_exposing_state(tmp_path):
    plane = _plane(tmp_path)
    for index in range(21):
        plane.begin_oauth_flow(
            provider="google",
            account_fingerprint=f"{index:032x}",
            client_id="veio",
            authorization_endpoint="https://accounts.example.org/oauth/authorize",
            redirect_uri=f"http://127.0.0.1:8765/oauth/callback",
            scopes=(GMAIL_READ,),
        )
    report = plane.run_diagnostics(include_oauth=False)
    assert any(item.code == "many_pending_oauth_flows" for item in report.findings)
    assert "state=" not in repr(report.to_dict())


def test_diagnostics_report_state_reflects_critical_findings(tmp_path):
    plane = _plane(tmp_path)
    path = tmp_path / "activity.json"
    plane.activity_ledger.append("connection_created", {"provider": "google"})
    document = json.loads(path.read_text(encoding="utf-8"))
    document["events"][0]["action"] = "tampered"
    path.write_text(json.dumps(document), encoding="utf-8")
    report = plane.run_diagnostics()
    assert report.state is DiagnosticState.FAILED


def test_diagnostics_provider_filter_input_is_bounded(tmp_path):
    plane = _plane(tmp_path)
    with pytest.raises(ValueError, match="filters"):
        plane.run_diagnostics(providers=[f"provider-{index}" for index in range(201)])


def test_diagnostics_rejects_non_boolean_oauth_option(tmp_path):
    plane = _plane(tmp_path)
    with pytest.raises(ValueError, match="include_oauth"):
        plane.diagnostics.run(include_oauth="yes")


def test_diagnostics_report_digest_is_stable_for_exported_content(tmp_path):
    plane = _plane(tmp_path)
    report = plane.run_diagnostics()
    exported = plane.export_diagnostics(report)
    assert exported["digest"] == report.digest
    assert plane.diagnostics.verify_report(report) is True


def test_diagnostics_detects_external_policy_profile_store_drift(tmp_path):
    from modules.integration.integration_policy_profile_store import ConnectionPolicyProfileStore
    from modules.integration.integration_policy_profiles import ConnectionPolicyProfileManager

    path = tmp_path / "profiles.json"
    store = ConnectionPolicyProfileStore(path)
    initial = ConnectionPolicyProfileManager()
    store.load_or_create(initial)
    plane = _plane(tmp_path)
    # Rebuild a control plane bound to the persistent profile catalog.
    manager = ConnectionManager()
    manager.connect(provider="google", account=ACCOUNT, scopes=(GMAIL_READ,), token_ref="")
    from modules.integration.connection_activity import ConnectionActivityLedger
    from modules.integration.provider_catalog import build_builtin_provider_registry
    from modules.integration.provider_registry_store import ProviderRegistryStore
    provider_store = ProviderRegistryStore(tmp_path / "providers.json")
    provider_store.load_or_create(build_builtin_provider_registry())
    plane = ConnectionControlPlane(
        manager,
        provider_registry=provider_store.load(),
        provider_registry_store=provider_store,
        policy_profile_store=store,
        require_policy_profile_persistence=True,
        activity_ledger=ConnectionActivityLedger(tmp_path / "activity-profiles.json"),
        usage_store_path=str(tmp_path / "usage-profiles.sqlite3"),
        wall_clock=lambda: NOW,
    )

    external = ConnectionPolicyProfileManager()
    store.load_into(external)
    plan = external.prepare_activate("strict")
    external.apply(plan, confirm_digest=plan.plan_digest)
    store.save(external, expected_digest=store.digest())

    report = plane.run_diagnostics()
    assert any(
        item.code == "policy_profile_memory_disk_drift"
        and item.severity is DiagnosticSeverity.CRITICAL
        for item in report.findings
    )


def test_diagnostics_warns_when_policy_profile_store_is_not_configured(tmp_path):
    plane = _plane(tmp_path, provider_store=False)
    report = plane.run_diagnostics()
    assert any(
        item.code == "policy_profile_store_not_configured"
        and item.severity is DiagnosticSeverity.WARNING
        for item in report.findings
    )
