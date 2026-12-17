# -*- coding: utf-8 -*-
"""Contract tests for named least-privilege connector policy profiles."""
from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from modules.integration.connection_access import ConnectionActionRequest
from modules.integration.connection_policy import ScopeAccess
from modules.integration.integration_policy_profiles import (
    ConnectionPolicyProfile,
    ConnectionPolicyProfileManager,
    PolicyDecision,
    PolicyProfileError,
    PolicyProfileKind,
    ProfileMutationKind,
    builtin_policy_profiles,
)
from modules.integration.provider_registry import (
    EndpointKind,
    ProviderAction,
    ProviderAuthMode,
    ProviderEndpoint,
    ProviderFeature,
    ProviderManifest,
    ProviderRisk,
    ProviderTrust,
)


NOW = datetime(2026, 12, 17, 0, 0, 0, tzinfo=timezone.utc)
GMAIL_READ = "https://www.googleapis.com/auth/gmail.readonly"
GMAIL_SEND = "https://www.googleapis.com/auth/gmail.send"


class _Clock:
    def __init__(self):
        self.value = NOW

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


def _provider(
    provider_id="google",
    *,
    trust=ProviderTrust.REVIEWED,
    enabled=True,
    risk=ProviderRisk.MEDIUM,
    domain="googleapis.com",
    actions=(),
    scopes=(GMAIL_READ, GMAIL_SEND),
):
    return ProviderManifest(
        provider_id=provider_id,
        display_name="Google Workspace",
        category="productivity",
        auth_mode=ProviderAuthMode.MCP_OAUTH,
        trust=trust,
        risk=risk,
        endpoints=(
            ProviderEndpoint(
                key="mcp",
                url=f"https://mcp.{domain}/mcp",
                kind=EndpointKind.MCP,
            ),
        ),
        features=(ProviderFeature.MCP, ProviderFeature.READ),
        scopes=tuple(scopes),
        actions=tuple(actions),
        description="Reviewed connector fixture.",
        documentation_url="https://developers.example.org/",
        homepage_url="https://example.org/",
        enabled=enabled,
    )


def _request(
    *,
    provider="google",
    action="mail.read",
    access=ScopeAccess.READ,
    destructive=False,
):
    return ConnectionActionRequest(
        provider=provider,
        account="user@example.test",
        action=action,
        description="A user-requested provider action.",
        permission="network",
        minimum_access=access,
        all_of=("mail.read",),
        destructive=destructive,
        risk="low",
    )


def _custom_profile(**changes):
    base = next(item for item in builtin_policy_profiles() if item.profile_id == "balanced")
    value = base.to_dict()
    value.update({
        "profile_id": "team_custom",
        "display_name": "Team custom",
        "kind": PolicyProfileKind.CUSTOM.value,
    })
    value.update(changes)
    return ConnectionPolicyProfile.from_dict(value)


def test_builtins_are_complete_and_administrative_scopes_are_disabled():
    profiles = {item.profile_id: item for item in builtin_policy_profiles()}
    assert set(profiles) == {"strict", "balanced", "read_only", "developer"}
    for profile in profiles.values():
        assert profile.allow_admin_scopes is False
        assert profile.max_scope_access is not ScopeAccess.ADMIN
        assert profile.require_central_approval is True
    assert profiles["strict"].allow_write_actions is False
    assert profiles["balanced"].allow_write_actions is False
    assert profiles["read_only"].allow_write_actions is False
    assert profiles["developer"].allow_write_actions is True


def test_built_in_profiles_provide_usage_limit_objects():
    for profile in builtin_policy_profiles():
        policy = profile.usage_policy()
        assert policy.daily_call_limit == profile.daily_call_limit
        assert policy.minute_call_limit == profile.minute_call_limit
        assert policy.burst_capacity == profile.burst_capacity
        assert policy.max_pending_reservations == profile.max_pending_reservations


def test_manager_starts_with_balanced_profile():
    manager = ConnectionPolicyProfileManager()
    assert manager.active_profile_id == "balanced"
    assert manager.active_profile.kind is PolicyProfileKind.BALANCED
    assert len(manager.list_profiles()) == 4


def test_balanced_profile_allows_reviewed_medium_risk_provider():
    result = ConnectionPolicyProfileManager().evaluate_provider(_provider())
    assert result.decision is PolicyDecision.ALLOW
    assert result.central_approval_required is True


def test_unreviewed_provider_is_denied_by_balanced_profile():
    result = ConnectionPolicyProfileManager().evaluate_provider(
        _provider(trust=ProviderTrust.USER_DEFINED, enabled=False)
    )
    assert result.decision is PolicyDecision.DENY
    assert "provider_not_reviewed" in result.reason_codes


def test_disabled_provider_is_denied():
    result = ConnectionPolicyProfileManager().evaluate_provider(_provider(enabled=False))
    assert result.decision is PolicyDecision.DENY
    assert "provider_disabled" in result.reason_codes


def test_strict_profile_rejects_high_risk_provider():
    result = ConnectionPolicyProfileManager().evaluate_provider(
        _provider(risk=ProviderRisk.HIGH), profile_id="strict"
    )
    assert result.decision is PolicyDecision.DENY
    assert "provider_risk_exceeds_profile" in result.reason_codes


def test_provider_allowlist_and_denylist_are_enforced():
    manager = ConnectionPolicyProfileManager()
    allow = _custom_profile(allowed_providers=("google",))
    create = manager.prepare_create(allow)
    manager.apply(create, confirm_digest=create.plan_digest)
    assert manager.evaluate_provider(_provider(), profile_id="team_custom").decision is PolicyDecision.ALLOW

    other = ConnectionPolicyProfileManager()
    deny = _custom_profile(denied_providers=("google",))
    create = other.prepare_create(deny)
    other.apply(create, confirm_digest=create.plan_digest)
    result = other.evaluate_provider(_provider(), profile_id="team_custom")
    assert result.decision is PolicyDecision.DENY
    assert "provider_denied_by_profile" in result.reason_codes


def test_exact_domain_and_subdomain_allowlist_matching():
    manager = ConnectionPolicyProfileManager()
    profile = _custom_profile(allowed_domains=("googleapis.com",))
    plan = manager.prepare_create(profile)
    manager.apply(plan, confirm_digest=plan.plan_digest)
    assert manager.evaluate_provider(_provider(), profile_id="team_custom").decision is PolicyDecision.ALLOW


def test_lookalike_domain_does_not_match_allowlist():
    manager = ConnectionPolicyProfileManager()
    profile = _custom_profile(allowed_domains=("googleapis.com",))
    plan = manager.prepare_create(profile)
    manager.apply(plan, confirm_digest=plan.plan_digest)
    result = manager.evaluate_provider(
        _provider(domain="googleapis.com.attacker.example"),
        profile_id="team_custom",
    )
    assert result.decision is PolicyDecision.DENY
    assert "provider_domain_not_allowlisted" in result.reason_codes


def test_domain_denylist_overrides_allowlist():
    manager = ConnectionPolicyProfileManager()
    profile = _custom_profile(
        allowed_domains=("googleapis.com",),
        denied_domains=("mcp.googleapis.com",),
    )
    plan = manager.prepare_create(profile)
    manager.apply(plan, confirm_digest=plan.plan_digest)
    result = manager.evaluate_provider(_provider(), profile_id="team_custom")
    assert result.decision is PolicyDecision.DENY
    assert "provider_domain_denied" in result.reason_codes


def test_privacy_profile_denies_external_provider_and_oauth_consent():
    manager = ConnectionPolicyProfileManager()
    profile = _custom_profile(privacy_mode=True)
    plan = manager.prepare_create(profile)
    manager.apply(plan, confirm_digest=plan.plan_digest)
    provider = manager.evaluate_provider(_provider(), profile_id="team_custom")
    oauth = manager.evaluate_oauth_scopes(
        "google", (GMAIL_READ,), provider_is_trusted=True, profile_id="team_custom"
    )
    assert provider.decision is PolicyDecision.DENY
    assert oauth.decision is PolicyDecision.DENY
    assert "privacy_mode_enabled" in oauth.reason_codes


def test_read_only_profile_denies_write_action():
    result = ConnectionPolicyProfileManager().evaluate_action(
        _request(action="mail.send", access=ScopeAccess.WRITE),
        _provider(),
        profile_id="read_only",
    )
    assert result.decision is PolicyDecision.DENY
    assert "write_action_disabled" in result.reason_codes


def test_developer_profile_marks_write_action_for_central_review():
    result = ConnectionPolicyProfileManager().evaluate_action(
        _request(action="mail.send", access=ScopeAccess.WRITE),
        _provider(),
        profile_id="developer",
    )
    assert result.decision is PolicyDecision.REVIEW
    assert result.central_approval_required is True
    assert "write_action_requires_central_approval" in result.reason_codes


def test_destructive_action_requires_central_approval():
    action = ProviderAction(
        name="mail.delete",
        description="Delete one message.",
        capability="mail.delete",
        permission="network",
        destructive=True,
        risk=ProviderRisk.MEDIUM,
        required_scopes=(GMAIL_SEND,),
    )
    result = ConnectionPolicyProfileManager().evaluate_action(
        _request(action="mail.delete", access=ScopeAccess.WRITE, destructive=True),
        _provider(actions=(action,)),
        profile_id="developer",
    )
    assert result.decision is PolicyDecision.REVIEW
    assert result.central_approval_required is True
    assert "destructive_action_requires_central_approval" in result.reason_codes


def test_action_risk_above_profile_ceiling_is_denied():
    action = ProviderAction(
        name="mail.delete",
        description="Delete one message.",
        capability="mail.delete",
        permission="network",
        destructive=False,
        risk=ProviderRisk.HIGH,
        required_scopes=(GMAIL_SEND,),
    )
    result = ConnectionPolicyProfileManager().evaluate_action(
        _request(action="mail.delete", access=ScopeAccess.WRITE),
        _provider(actions=(action,)),
        profile_id="balanced",
    )
    assert result.decision is PolicyDecision.DENY
    assert "action_risk_exceeds_profile" in result.reason_codes


def test_oauth_read_scope_is_allowed_by_balanced_profile():
    result = ConnectionPolicyProfileManager().evaluate_oauth_scopes(
        "google", (GMAIL_READ,), provider_is_trusted=True
    )
    assert result.decision is PolicyDecision.ALLOW
    assert result.scope_assessment is not None


def test_oauth_write_scope_is_denied_by_balanced_profile():
    result = ConnectionPolicyProfileManager().evaluate_oauth_scopes(
        "google", (GMAIL_SEND,), provider_is_trusted=True
    )
    assert result.decision is PolicyDecision.DENY
    assert any(code in result.reason_codes for code in ("write_scope_denied", "oauth_scope_denied"))


def test_oauth_administrative_scope_is_never_allowed():
    result = ConnectionPolicyProfileManager().evaluate_oauth_scopes(
        "google", ("https://www.googleapis.com/auth/drive",),
        provider_is_trusted=True, profile_id="developer",
    )
    assert result.decision is PolicyDecision.DENY


def test_unknown_scope_requires_review_in_developer_profile():
    result = ConnectionPolicyProfileManager().evaluate_oauth_scopes(
        "google", ("vendor.custom.read",),
        provider_is_trusted=True, profile_id="developer",
    )
    assert result.decision is PolicyDecision.REVIEW
    assert "oauth_scope_requires_review" in result.reason_codes


def test_unreviewed_provider_is_denied_even_in_developer_profile():
    result = ConnectionPolicyProfileManager().evaluate_oauth_scopes(
        "google", (GMAIL_READ,), provider_is_trusted=False, profile_id="developer"
    )
    assert result.decision is PolicyDecision.DENY
    assert "provider_not_reviewed" in result.reason_codes


def test_custom_profile_rejects_admin_scope_privacy_override_and_read_write_mismatch():
    manager = ConnectionPolicyProfileManager()
    assert manager.validate_profile(_custom_profile(allow_admin_scopes=True))
    assert manager.validate_profile(_custom_profile(privacy_mode=True, allow_unreviewed_providers=True))
    assert manager.validate_profile(_custom_profile(allow_write_actions=True, max_scope_access=ScopeAccess.READ))


def test_create_requires_custom_kind_and_digest_confirmation():
    manager = ConnectionPolicyProfileManager()
    base = next(item for item in builtin_policy_profiles() if item.profile_id == "balanced")
    custom = replace(base, profile_id="team_custom", display_name="Team", kind=PolicyProfileKind.CUSTOM)
    plan = manager.prepare_create(custom)
    with pytest.raises(PolicyProfileError, match="confirmation"):
        manager.apply(plan, confirm_digest="wrong")
    result = manager.apply(plan, confirm_digest=plan.plan_digest)
    assert result.kind is ProfileMutationKind.CREATE
    assert manager.get_profile("team_custom") == custom


def test_create_rejects_builtin_ids_and_duplicate_ids():
    manager = ConnectionPolicyProfileManager()
    base = next(item for item in builtin_policy_profiles() if item.profile_id == "balanced")
    fake = replace(base, kind=PolicyProfileKind.CUSTOM)
    with pytest.raises(PolicyProfileError):
        manager.prepare_create(fake)
    custom = replace(base, profile_id="team_custom", display_name="Team", kind=PolicyProfileKind.CUSTOM)
    plan = manager.prepare_create(custom)
    manager.apply(plan, confirm_digest=plan.plan_digest)
    with pytest.raises(PolicyProfileError):
        manager.prepare_create(custom)


def test_activation_only_changes_active_profile_after_confirmed_plan():
    manager = ConnectionPolicyProfileManager()
    plan = manager.prepare_activate("strict")
    assert manager.active_profile_id == "balanced"
    result = manager.apply(plan, confirm_digest=plan.plan_digest)
    assert result.kind is ProfileMutationKind.ACTIVATE
    assert manager.active_profile_id == "strict"


def test_update_increments_custom_profile_version_and_cannot_modify_builtin():
    manager = ConnectionPolicyProfileManager()
    base = next(item for item in builtin_policy_profiles() if item.profile_id == "balanced")
    custom = replace(base, profile_id="team_custom", display_name="Team", kind=PolicyProfileKind.CUSTOM)
    create = manager.prepare_create(custom)
    manager.apply(create, confirm_digest=create.plan_digest)
    update = manager.prepare_update(replace(custom, daily_call_limit=700))
    manager.apply(update, confirm_digest=update.plan_digest)
    assert manager.get_profile("team_custom").daily_call_limit == 700
    assert manager.get_profile("team_custom").version == 2
    with pytest.raises(PolicyProfileError):
        manager.prepare_update(manager.get_profile("balanced"))


def test_active_custom_profile_cannot_be_deleted_until_switched_away():
    manager = ConnectionPolicyProfileManager()
    base = next(item for item in builtin_policy_profiles() if item.profile_id == "balanced")
    custom = replace(base, profile_id="team_custom", display_name="Team", kind=PolicyProfileKind.CUSTOM)
    create = manager.prepare_create(custom)
    manager.apply(create, confirm_digest=create.plan_digest)
    activate = manager.prepare_activate("team_custom")
    manager.apply(activate, confirm_digest=activate.plan_digest)
    with pytest.raises(PolicyProfileError, match="active"):
        manager.prepare_delete("team_custom")
    switch = manager.prepare_activate("balanced")
    manager.apply(switch, confirm_digest=switch.plan_digest)
    remove = manager.prepare_delete("team_custom")
    manager.apply(remove, confirm_digest=remove.plan_digest)
    assert manager.get_profile("team_custom") is None


def test_expired_or_stale_profile_plans_are_rejected():
    clock = _Clock()
    manager = ConnectionPolicyProfileManager(clock=clock)
    first = manager.prepare_activate("strict")
    second = manager.prepare_activate("developer")
    manager.apply(second, confirm_digest=second.plan_digest)
    with pytest.raises(PolicyProfileError, match="changed"):
        manager.apply(first, confirm_digest=first.plan_digest)

    another = ConnectionPolicyProfileManager(clock=clock)
    stale = another.prepare_activate("strict")
    clock.advance(601)
    with pytest.raises(PolicyProfileError, match="expired"):
        another.apply(stale, confirm_digest=stale.plan_digest)


def test_profile_export_import_round_trip_preserves_catalogue_digest():
    manager = ConnectionPolicyProfileManager()
    document = manager.export_document()
    imported = ConnectionPolicyProfileManager()
    imported.import_document(document)
    assert imported.active_profile_id == "balanced"
    assert imported.catalog_digest() == manager.catalog_digest()


def test_profile_import_detects_tampering_and_rejects_builtin_privilege_override():
    import hashlib

    manager = ConnectionPolicyProfileManager()
    document = manager.export_document()
    tampered = dict(document)
    tampered["active_profile_id"] = "strict"
    with pytest.raises(PolicyProfileError, match="digest"):
        ConnectionPolicyProfileManager().import_document(tampered)

    document = manager.export_document()
    document["profiles"][0]["max_scope_access"] = ScopeAccess.ADMIN.value
    payload = {key: value for key, value in document.items() if key != "digest"}
    document["digest"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    with pytest.raises(PolicyProfileError):
        ConnectionPolicyProfileManager().import_document(document)


def test_custom_profile_rejects_private_ip_domain_rules_and_bad_allowlists():
    for changes in (
        {"allowed_domains": ("127.0.0.1",)},
        {"allowed_domains": ("localhost",)},
        {"allowed_domains": ("*.example.org",)},
        {"allowed_providers": ("../bad",)},
        {"allowed_actions": ("bad action",)},
    ):
        with pytest.raises(PolicyProfileError):
            _custom_profile(**changes)


def test_profile_evaluation_carries_digest_without_account_identifier():
    result = ConnectionPolicyProfileManager().evaluate_provider(_provider())
    assert len(result.profile_digest) == 64
    assert "user@example.test" not in repr(result.to_dict())
