# -*- coding: utf-8 -*-
"""Tests for provider installation, trust review and safe lifecycle mutations."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from modules.integration.connection_policy import ConnectionScopePolicy
from modules.integration.provider_lifecycle import (
    ProviderFindingSeverity,
    ProviderLifecycleError,
    ProviderLifecycleManager,
    ProviderMutationKind,
)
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
from modules.integration.veio_connectors import ConnectionManager


class _Clock:
    def __init__(self):
        self.value = datetime(2026, 12, 17, 0, 0, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def _manifest(
    provider_id="custom_docs",
    *,
    endpoint="https://docs.example.org/mcp",
    allow_local_http=False,
    risk=ProviderRisk.MEDIUM,
    scopes=(),
    actions=(),
    trust=ProviderTrust.USER_DEFINED,
    enabled=True,
    version=1,
):
    return ProviderManifest(
        provider_id=provider_id,
        display_name="Custom Docs",
        category="productivity",
        auth_mode=ProviderAuthMode.MCP_OAUTH,
        trust=trust,
        risk=risk,
        endpoints=(
            ProviderEndpoint(
                key="mcp",
                url=endpoint,
                kind=EndpointKind.MCP,
                label="Custom Docs MCP",
                allow_local_http=allow_local_http,
            ),
        ),
        features=(ProviderFeature.MCP, ProviderFeature.READ),
        scopes=tuple(scopes),
        actions=tuple(actions),
        description="User-defined documentation connector.",
        documentation_url="https://docs.example.org/",
        homepage_url="https://example.org/",
        enabled=enabled,
        requires_explicit_consent=True,
        version=version,
    )


def _manager(registry=None, *, clock=None, connection_manager=None):
    return ProviderLifecycleManager(
        registry or ProviderRegistry(),
        connection_manager=connection_manager,
        scope_policy=ConnectionScopePolicy(),
        clock=clock,
    )


def test_validate_accepts_https_user_defined_medium_risk_manifest():
    lifecycle = _manager()
    report = lifecycle.validate_manifest(_manifest())
    assert report.valid is True
    assert report.requires_review is True
    assert report.endpoint_count == 1
    assert report.trust == ProviderTrust.USER_DEFINED.value
    assert any(item.code == "provider_risk_review" for item in report.findings)


def test_install_plan_forces_untrusted_provider_to_disabled_state():
    lifecycle = _manager()
    candidate = _manifest(trust=ProviderTrust.REVIEWED, enabled=True)
    plan = lifecycle.prepare_install(candidate)
    assert plan.kind is ProviderMutationKind.INSTALL
    assert plan.candidate_manifest.trust is ProviderTrust.USER_DEFINED
    assert plan.candidate_manifest.enabled is False


def test_install_requires_exact_plan_digest_confirmation():
    lifecycle = _manager()
    plan = lifecycle.prepare_install(_manifest())
    with pytest.raises(ProviderLifecycleError, match="digest confirmation"):
        lifecycle.apply(plan, confirm_digest="wrong")
    assert lifecycle.registry.resolve("custom_docs") is None


def test_install_applies_only_after_digest_confirmation():
    lifecycle = _manager()
    plan = lifecycle.prepare_install(_manifest())
    result = lifecycle.apply(plan, confirm_digest=plan.plan_digest)
    installed = lifecycle.registry.resolve("custom_docs")
    assert result.applied is True
    assert result.kind is ProviderMutationKind.INSTALL
    assert installed.trust is ProviderTrust.USER_DEFINED
    assert installed.enabled is False
    assert installed.version == 1


def test_user_manifest_cannot_replace_or_spoof_builtin_provider_id():
    lifecycle = _manager()
    with pytest.raises(ProviderLifecycleError, match="reserved"):
        lifecycle.prepare_install(_manifest("google"))


def test_install_rejects_untrusted_manifest_with_private_or_local_endpoint():
    lifecycle = _manager()
    with pytest.raises(ProviderLifecycleError, match="validation"):
        lifecycle.prepare_install(_manifest(endpoint="https://127.0.0.1/private"))


def test_install_rejects_plain_http_remote_endpoint():
    lifecycle = _manager()
    with pytest.raises(ProviderLifecycleError):
        lifecycle.prepare_install(_manifest(endpoint="http://docs.example.org/mcp"))


def test_loopback_http_endpoint_requires_explicit_local_endpoint_confirmation():
    lifecycle = _manager()
    manifest = _manifest(
        endpoint="http://127.0.0.1:8765/mcp",
        allow_local_http=True,
    )
    with pytest.raises(ProviderLifecycleError, match="validation"):
        lifecycle.prepare_install(manifest)
    plan = lifecycle.prepare_install(manifest, allow_local_endpoint=True)
    assert any(
        row.code == "local_endpoint_review"
        for row in plan.findings
    )


def test_critical_risk_provider_is_rejected():
    lifecycle = _manager()
    with pytest.raises(ProviderLifecycleError, match="validation"):
        lifecycle.prepare_install(_manifest(risk=ProviderRisk.CRITICAL))


def test_unknown_risk_provider_requires_review_but_cannot_claim_trust():
    lifecycle = _manager()
    report = lifecycle.validate_manifest(_manifest(risk=ProviderRisk.UNKNOWN))
    assert report.valid is True
    assert report.requires_review is True
    assert report.trust == ProviderTrust.USER_DEFINED.value


def test_manifest_action_with_critical_risk_is_denied():
    from modules.integration.provider_registry import ProviderAction

    action = ProviderAction(
        name="delete_all",
        description="Delete all remote records.",
        capability="documents.delete",
        permission="network",
        destructive=True,
        risk=ProviderRisk.CRITICAL,
        required_scopes=(),
    )
    lifecycle = _manager()
    report = lifecycle.validate_manifest(_manifest(actions=(action,)))
    assert report.valid is False
    assert any(item.code == "provider_action_risk_denied" for item in report.findings)


def test_destructive_action_without_required_scopes_is_denied():
    from modules.integration.provider_registry import ProviderAction

    action = ProviderAction(
        name="delete_document",
        description="Delete a document.",
        capability="documents.delete",
        permission="network",
        destructive=True,
        risk=ProviderRisk.HIGH,
        required_scopes=(),
    )
    report = _manager().validate_manifest(_manifest(actions=(action,)))
    assert report.valid is False
    assert any(item.code == "destructive_action_without_scope" for item in report.findings)


def test_unknown_scope_is_flagged_for_review_not_silently_trusted():
    lifecycle = _manager()
    report = lifecycle.validate_manifest(
        _manifest(scopes=("vendor.private.full_access",))
    )
    assert report.valid is True
    assert report.requires_review is True
    assert any(item.code == "provider_scope_review" for item in report.findings)


def test_admin_like_scope_is_denied_by_default():
    lifecycle = _manager()
    report = lifecycle.validate_manifest(
        _manifest(scopes=("admin",))
    )
    assert report.valid is False
    assert any(item.code == "provider_scope_denied" for item in report.findings)


def test_update_cannot_overwrite_a_reviewed_or_builtin_provider():
    from modules.integration.provider_catalog import build_builtin_provider_registry

    lifecycle = _manager(build_builtin_provider_registry())
    with pytest.raises(ProviderLifecycleError, match="cannot be replaced"):
        lifecycle.prepare_update(_manifest("google"))


def test_update_plan_increments_manifest_version_and_preserves_user_trust():
    registry = ProviderRegistry((_manifest(),))
    lifecycle = _manager(registry)
    plan = lifecycle.prepare_update(_manifest(version=99, description="Updated description."))
    assert plan.kind is ProviderMutationKind.UPDATE
    assert plan.candidate_manifest.version == 2
    assert plan.candidate_manifest.trust is ProviderTrust.USER_DEFINED
    result = lifecycle.apply(plan, confirm_digest=plan.plan_digest)
    assert result.applied is True
    assert lifecycle.registry.resolve("custom_docs").description == "Updated description."
    assert lifecycle.registry.resolve("custom_docs").version == 2


def test_update_plan_goes_stale_when_registry_changes():
    registry = ProviderRegistry((_manifest(),))
    lifecycle = _manager(registry)
    plan = lifecycle.prepare_update(_manifest(description="Changed."))
    registry.register(_manifest("other_docs"))
    with pytest.raises(ProviderLifecycleError, match="changed after"):
        lifecycle.apply(plan, confirm_digest=plan.plan_digest)


def test_review_requires_exact_human_acknowledgement():
    registry = ProviderRegistry((_manifest(enabled=False),))
    lifecycle = _manager(registry)
    with pytest.raises(ProviderLifecycleError, match="acknowledgement"):
        lifecycle.prepare_review(
            "custom_docs",
            reviewer_acknowledgement="yes",
        )


def test_review_promotes_only_after_validation_and_exact_confirmation():
    registry = ProviderRegistry((_manifest(enabled=False),))
    lifecycle = _manager(registry)
    plan = lifecycle.prepare_review(
        "custom_docs",
        reviewer_acknowledgement="I reviewed provider endpoints and OAuth scopes",
    )
    assert plan.kind is ProviderMutationKind.REVIEW
    assert plan.candidate_manifest.trust is ProviderTrust.REVIEWED
    assert plan.candidate_manifest.enabled is False
    lifecycle.apply(plan, confirm_digest=plan.plan_digest)
    reviewed = registry.resolve("custom_docs")
    assert reviewed.trust is ProviderTrust.REVIEWED
    assert reviewed.enabled is False


def test_provider_cannot_be_enabled_before_review():
    registry = ProviderRegistry((_manifest(enabled=False),))
    lifecycle = _manager(registry)
    with pytest.raises(ProviderLifecycleError, match="complete review"):
        lifecycle.prepare_enable("custom_docs", enabled=True)


def test_reviewed_provider_can_be_enabled_and_disabled_with_plans():
    registry = ProviderRegistry((replace(
        _manifest(enabled=False), trust=ProviderTrust.REVIEWED
    ),))
    lifecycle = _manager(registry)
    enable = lifecycle.prepare_enable("custom_docs", enabled=True)
    lifecycle.apply(enable, confirm_digest=enable.plan_digest)
    assert registry.resolve("custom_docs").enabled is True

    disable = lifecycle.prepare_enable("custom_docs", enabled=False)
    lifecycle.apply(disable, confirm_digest=disable.plan_digest)
    assert registry.resolve("custom_docs").enabled is False


def test_enable_plan_rejects_non_boolean_flags():
    lifecycle = _manager(ProviderRegistry((_manifest(trust=ProviderTrust.REVIEWED),)))
    with pytest.raises(ProviderLifecycleError, match="boolean"):
        lifecycle.prepare_enable("custom_docs", enabled="yes")


def test_provider_removal_without_connections_requires_confirmed_plan():
    registry = ProviderRegistry((_manifest(),))
    lifecycle = _manager(registry)
    plan = lifecycle.prepare_remove("custom_docs")
    assert plan.kind is ProviderMutationKind.REMOVE
    assert plan.active_connections == 0
    result = lifecycle.apply(plan, confirm_digest=plan.plan_digest)
    assert result.applied is True
    assert registry.resolve("custom_docs") is None


def test_provider_removal_with_active_connections_requires_separate_confirmation():
    registry = ProviderRegistry((_manifest(),))
    connections = ConnectionManager()
    connections.connect(
        provider="custom_docs",
        account="workspace",
        scopes=(),
        token_ref="",
    )
    lifecycle = _manager(registry, connection_manager=connections)
    plan = lifecycle.prepare_remove("custom_docs")
    assert plan.active_connections == 1
    assert plan.requires_explicit_connection_revocation is True
    with pytest.raises(ProviderLifecycleError, match="explicit confirmation"):
        lifecycle.apply(plan, confirm_digest=plan.plan_digest)
    assert registry.resolve("custom_docs") is not None
    assert connections.list("custom_docs")[0]["status"] == "connected"


def test_confirmed_provider_removal_revokes_active_connections_before_registry_removal():
    registry = ProviderRegistry((_manifest(),))
    connections = ConnectionManager()
    connections.connect(
        provider="custom_docs",
        account="workspace",
        scopes=(),
        token_ref="",
    )
    lifecycle = _manager(registry, connection_manager=connections)
    plan = lifecycle.prepare_remove("custom_docs")
    result = lifecycle.apply(
        plan,
        confirm_digest=plan.plan_digest,
        revoke_connections=True,
    )
    assert result.revoked_connections == 1
    assert registry.resolve("custom_docs") is None
    row = connections.list("custom_docs")[0]
    assert row["status"] == "revoked"
    assert row["token_ref"] == ""


def test_removal_never_removes_curated_provider():
    from modules.integration.provider_catalog import build_builtin_provider_registry

    registry = build_builtin_provider_registry()
    lifecycle = _manager(registry)
    with pytest.raises(ProviderLifecycleError, match="cannot be removed"):
        lifecycle.prepare_remove("google")


def test_remove_plan_goes_stale_when_active_connections_change():
    registry = ProviderRegistry((_manifest(),))
    connections = ConnectionManager()
    lifecycle = _manager(registry, connection_manager=connections)
    plan = lifecycle.prepare_remove("custom_docs")
    connections.connect("custom_docs", "new-account", (), token_ref="")
    with pytest.raises(ProviderLifecycleError, match="explicit confirmation"):
        # Active connections added after preview require a fresh revocation
        # confirmation; the registry digest itself remains unchanged.
        lifecycle.apply(plan, confirm_digest=plan.plan_digest)


def test_plan_expiry_blocks_delayed_mutation():
    clock = _Clock()
    registry = ProviderRegistry((_manifest(),))
    lifecycle = _manager(registry, clock=clock)
    plan = lifecycle.prepare_update(_manifest(description="Later"))
    clock.advance(601)
    with pytest.raises(ProviderLifecycleError, match="expired"):
        lifecycle.apply(plan, confirm_digest=plan.plan_digest)


def test_plan_cancellation_is_idempotent():
    registry = ProviderRegistry((_manifest(),))
    lifecycle = _manager(registry)
    plan = lifecycle.prepare_update(_manifest(description="Cancelled"))
    assert lifecycle.cancel(plan.plan_id) is True
    assert lifecycle.cancel(plan.plan_id) is False
    with pytest.raises(ProviderLifecycleError, match="not registered"):
        lifecycle.apply(plan, confirm_digest=plan.plan_digest)


def test_pending_plans_only_return_live_plans():
    clock = _Clock()
    registry = ProviderRegistry((_manifest(),))
    lifecycle = _manager(registry, clock=clock)
    plan = lifecycle.prepare_update(_manifest(description="Future"))
    assert plan in lifecycle.pending_plans()
    clock.advance(601)
    assert lifecycle.pending_plans() == ()


def test_provider_lifecycle_audit_contains_only_provider_action_and_decision():
    audit = []
    registry = ProviderRegistry()
    lifecycle = ProviderLifecycleManager(registry, audit=lambda event, payload: audit.append((event, payload)))
    plan = lifecycle.prepare_install(_manifest())
    lifecycle.apply(plan, confirm_digest=plan.plan_digest)
    text = repr(audit)
    assert "custom_docs" in text
    assert "workspace@example.org" not in text
    assert "access_token" not in text


def test_invalid_provider_registry_and_ttl_are_rejected():
    with pytest.raises(ProviderLifecycleError, match="ProviderRegistry"):
        ProviderLifecycleManager(None)
    with pytest.raises(ProviderLifecycleError, match="TTL"):
        ProviderLifecycleManager(ProviderRegistry(), plan_ttl_seconds=1)


def test_registry_snapshot_is_unchanged_when_plan_is_cancelled():
    registry = ProviderRegistry()
    lifecycle = _manager(registry)
    before = registry.snapshot().digest
    plan = lifecycle.prepare_install(_manifest())
    assert registry.snapshot().digest == before
    lifecycle.cancel(plan.plan_id)
    assert registry.snapshot().digest == before


def test_enable_review_remove_sequence_is_explicit_and_versioned():
    registry = ProviderRegistry((_manifest(enabled=False),))
    lifecycle = _manager(registry)
    review = lifecycle.prepare_review(
        "custom_docs",
        reviewer_acknowledgement="I reviewed provider endpoints and OAuth scopes",
    )
    lifecycle.apply(review, confirm_digest=review.plan_digest)
    enable = lifecycle.prepare_enable("custom_docs", enabled=True)
    lifecycle.apply(enable, confirm_digest=enable.plan_digest)
    current = registry.resolve("custom_docs")
    assert current.enabled is True
    assert current.trust is ProviderTrust.REVIEWED
    assert current.version == 3
    disable = lifecycle.prepare_enable("custom_docs", enabled=False)
    lifecycle.apply(disable, confirm_digest=disable.plan_digest)
    remove = lifecycle.prepare_remove("custom_docs")
    lifecycle.apply(remove, confirm_digest=remove.plan_digest)
    assert registry.resolve("custom_docs") is None
