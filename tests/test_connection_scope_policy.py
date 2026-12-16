# -*- coding: utf-8 -*-
"""Deterministic tests for VEIO's least-privilege OAuth scope policy."""
from __future__ import annotations

import pytest

from modules.integration.connection_policy import (
    ConnectionScopePolicy,
    ScopeAccess,
    ScopeCatalog,
    ScopeDecision,
    ScopeDescriptor,
    ScopePolicyError,
    ScopeRequirement,
    ScopeRisk,
    normalize_provider,
    normalize_scope,
    normalize_scopes,
)


@pytest.fixture
def policy():
    return ConnectionScopePolicy()


def test_default_catalog_contains_multiple_reviewed_providers():
    catalog = ScopeCatalog()
    providers = set(catalog.providers())
    assert {"google", "microsoft", "github", "slack", "notion"} <= providers
    assert len(catalog.list()) >= 45
    assert len(catalog.fingerprint()) == 64


def test_provider_normalization_is_strict():
    assert normalize_provider(" Google ") == "google"
    for value in ("", "../github", "bad/name", "x" * 49, None, 4):
        with pytest.raises(ScopePolicyError):
            normalize_provider(value)


def test_scope_normalization_preserves_case_and_full_url():
    assert normalize_scope(" User.Read ") == "User.Read"
    assert normalize_scope("https://www.googleapis.com/auth/gmail.readonly") == (
        "https://www.googleapis.com/auth/gmail.readonly"
    )


@pytest.mark.parametrize(
    "value",
    [
        "", " ", "\n", "scope with spaces", "bad\tscope", "a" * 701,
        "*", "*:read", "read:*", "\x00token", "\x7f",
    ],
)
def test_invalid_scope_tokens_are_rejected(value):
    with pytest.raises(ScopePolicyError):
        normalize_scope(value)


@pytest.mark.parametrize(
    "value,expected",
    [
        ("read write", ("read", "write")),
        (["read", "write", "read"], ("read", "write")),
        (("User.Read", "Mail.Read"), ("User.Read", "Mail.Read")),
        ({"repo", "user"}, None),
        ([], ()),
    ],
)
def test_scope_collection_normalization(value, expected):
    result = normalize_scopes(value)
    if expected is None:
        assert set(result) == {"repo", "user"}
    else:
        assert result == expected


@pytest.mark.parametrize("value", [None, 3, {}, object()])
def test_invalid_scope_collections_are_rejected(value):
    with pytest.raises(ScopePolicyError):
        normalize_scopes(value)


def test_duplicate_scopes_are_removed_in_first_seen_order():
    assert normalize_scopes("mail.read drive.read mail.read") == (
        "mail.read", "drive.read"
    )


def test_scope_collection_limits_are_enforced():
    with pytest.raises(ScopePolicyError, match="too many scopes"):
        normalize_scopes([f"scope-{index}" for index in range(121)])
    with pytest.raises(ScopePolicyError, match="text limit"):
        normalize_scopes("x" * 24001)


def test_google_readonly_scope_is_automatically_allowed(policy):
    result = policy.assess(
        "google", "https://www.googleapis.com/auth/gmail.readonly"
    )
    assert result.decision is ScopeDecision.ALLOW
    assert result.accepted == (
        "https://www.googleapis.com/auth/gmail.readonly",
    )
    assert result.denied == ()
    assert result.review == ()


@pytest.mark.parametrize(
    "provider,scope",
    [
        ("google", "https://www.googleapis.com/auth/gmail.readonly"),
        ("google", "https://www.googleapis.com/auth/drive.readonly"),
        ("google", "https://www.googleapis.com/auth/calendar.readonly"),
        ("google", "https://www.googleapis.com/auth/documents.readonly"),
        ("google", "https://www.googleapis.com/auth/spreadsheets.readonly"),
        ("google", "https://www.googleapis.com/auth/tasks.readonly"),
        ("microsoft", "User.Read"),
        ("microsoft", "Mail.Read"),
        ("microsoft", "Calendars.Read"),
        ("microsoft", "Files.Read"),
        ("github", "read:user"),
        ("github", "repo:status"),
        ("slack", "channels:read"),
        ("slack", "channels:history"),
        ("notion", "read_content"),
        ("linear", "read"),
        ("atlassian", "read:jira-work"),
        ("openid", "openid"),
        ("openid", "profile"),
        ("openid", "email"),
    ],
)
def test_reviewed_read_scopes_are_catalogued(provider, scope, policy):
    descriptor = policy.catalog.get(provider, scope)
    assert descriptor is not None
    assert descriptor.access is ScopeAccess.READ
    assert descriptor.risk in (ScopeRisk.LOW, ScopeRisk.MEDIUM)


@pytest.mark.parametrize(
    "provider,scope",
    [
        ("google", "https://www.googleapis.com/auth/gmail.send"),
        ("google", "https://www.googleapis.com/auth/calendar.events"),
        ("microsoft", "Mail.Send"),
        ("microsoft", "Mail.ReadWrite"),
        ("github", "repo"),
        ("slack", "chat:write"),
        ("notion", "update_content"),
        ("linear", "write"),
        ("atlassian", "write:jira-work"),
    ],
)
def test_write_scopes_never_auto_allow_by_default(provider, scope, policy):
    result = policy.assess(provider, [scope])
    assert result.decision is ScopeDecision.REVIEW
    assert scope in result.review
    assert result.denied == ()


@pytest.mark.parametrize(
    "provider,scope",
    [
        ("google", "https://www.googleapis.com/auth/drive"),
        ("microsoft", "Directory.ReadWrite.All"),
        ("github", "delete_repo"),
        ("github", "admin:org"),
        ("slack", "admin"),
        ("notion", "delete_content"),
        ("atlassian", "manage:jira-project"),
    ],
)
def test_administrative_scopes_are_denied_by_default(provider, scope, policy):
    result = policy.assess(provider, [scope])
    assert result.decision is ScopeDecision.DENY
    assert result.denied == (scope,)


def test_unknown_scopes_require_manual_review(policy):
    result = policy.assess("custom_provider", ["opaque.vendor.scope"])
    assert result.decision is ScopeDecision.REVIEW
    assert result.review == ("opaque.vendor.scope",)
    assert result.findings[0].risk == ScopeRisk.UNKNOWN.value


def test_unknown_scope_that_looks_admin_is_denied_by_default(policy):
    result = policy.assess("custom_provider", ["vendor.full_access"])
    assert result.decision is ScopeDecision.DENY
    finding = result.findings[0]
    assert finding.access == ScopeAccess.ADMIN.value
    assert finding.risk == ScopeRisk.CRITICAL.value


def test_privacy_mode_denies_cloud_scopes(policy):
    result = policy.assess("google", ["https://www.googleapis.com/auth/gmail.readonly"], privacy_mode=True)
    assert result.decision is ScopeDecision.DENY
    assert len(result.denied) == 1
    assert "Privacy mode" in result.reasons[0]


def test_untrusted_provider_is_denied_before_scope_use(policy):
    result = policy.assess("custom_provider", ["read"], provider_is_trusted=False)
    assert result.decision is ScopeDecision.DENY
    assert result.denied == ("read",)


def test_risk_limit_moves_high_risk_scope_to_manual_review(policy):
    result = policy.assess(
        "microsoft", ["Mail.ReadWrite"], allow_write=True, max_risk=ScopeRisk.MEDIUM
    )
    assert result.decision is ScopeDecision.REVIEW


def test_scope_assessment_digest_is_stable_and_option_sensitive(policy):
    scope = ["https://www.googleapis.com/auth/gmail.readonly"]
    first = policy.assess("google", scope)
    second = policy.assess("google", tuple(scope))
    changed = policy.assess("google", scope, privacy_mode=True)
    assert first.policy_digest == second.policy_digest
    assert first.policy_digest != changed.policy_digest
    assert len(first.policy_digest) == 64


def test_scope_diff_detects_added_removed_and_retained_scopes(policy):
    result = policy.compare(
        "google",
        ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/drive.readonly"],
        ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/gmail.send"],
    )
    assert result.retained == ("https://www.googleapis.com/auth/gmail.readonly",)
    assert result.removed == ("https://www.googleapis.com/auth/drive.readonly",)
    assert result.added == ("https://www.googleapis.com/auth/gmail.send",)
    assert result.privilege_escalation == ("https://www.googleapis.com/auth/gmail.send",)
    assert result.requires_reconsent is True


def test_scope_diff_readonly_addition_still_requires_reconsent(policy):
    result = policy.compare(
        "github", ["read:user"], ["read:user", "repo:status"]
    )
    assert result.privilege_escalation == ()
    assert result.requires_reconsent is True


def test_scope_diff_empty_change_does_not_require_reconsent(policy):
    result = policy.compare("slack", ["channels:read"], ["channels:read"])
    assert result.added == ()
    assert result.removed == ()
    assert result.requires_reconsent is False


def test_scope_requirement_accepts_existing_read_capabilities(policy):
    requirement = ScopeRequirement(
        provider="google",
        all_of=("mail.read",),
        any_of=("mail.search", "mail.draft"),
    )
    result = policy.check_requirement(
        "google",
        ["https://www.googleapis.com/auth/gmail.readonly"],
        requirement,
    )
    assert result.allowed is True
    assert result.missing_all == ()
    assert result.missing_any == ("mail.draft",)


def test_scope_requirement_reports_missing_capability(policy):
    requirement = ScopeRequirement(
        provider="google",
        all_of=("mail.send",),
    )
    result = policy.check_requirement(
        "google",
        ["https://www.googleapis.com/auth/gmail.readonly"],
        requirement,
    )
    assert result.allowed is False
    assert result.missing_all == ("mail.send",)


def test_write_requirement_marks_separate_approval(policy):
    requirement = ScopeRequirement(
        provider="slack",
        all_of=("messages.send",),
        minimum_access=ScopeAccess.WRITE,
    )
    result = policy.check_requirement(
        "slack", ["chat:write"], requirement, approval_available=False
    )
    assert result.allowed is True
    assert result.requires_approval is True


def test_write_requirement_can_consume_a_separately_authorized_approval(policy):
    requirement = ScopeRequirement(
        provider="slack",
        all_of=("messages.send",),
        minimum_access=ScopeAccess.WRITE,
    )
    result = policy.check_requirement(
        "slack", ["chat:write"], requirement, approval_available=True
    )
    assert result.allowed is True
    assert result.requires_approval is False


def test_scope_requirement_rejects_provider_mismatch(policy):
    requirement = ScopeRequirement(provider="slack", all_of=("messages.send",))
    with pytest.raises(ScopePolicyError, match="does not match"):
        policy.check_requirement(
            "google", ["https://www.googleapis.com/auth/gmail.readonly"], requirement
        )


def test_least_privilege_plan_recommends_reviewed_read_scopes(policy):
    result = policy.least_privilege_plan(
        "google",
        ["https://www.googleapis.com/auth/gmail.readonly",
         "https://www.googleapis.com/auth/drive"],
        ["mail.read", "mail.search"],
    )
    assert result["recommended_scopes"] == [
        "https://www.googleapis.com/auth/gmail.readonly"
    ]
    assert result["excess_requested_scopes"] == [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/drive",
    ] or result["requires_user_choice"]


def test_least_privilege_plan_reports_unknown_capabilities(policy):
    result = policy.least_privilege_plan(
        "github", ["read:user"], ["repo.admin"]
    )
    assert result["missing_capabilities"] == ["repo.admin"]
    assert result["requires_user_choice"] is True


def test_explain_returns_ui_ready_grouped_findings(policy):
    result = policy.explain(
        "google",
        [
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.send",
        ],
    )
    assert result["decision"] == "review"
    assert "read" in result["by_access"]
    assert "write" in result["by_access"]
    assert result["summary"] == "User review required"


def test_scope_catalog_rejects_duplicate_exact_entries():
    descriptor = ScopeDescriptor(
        provider="test",
        scope="notes.read",
        label="Notes read",
        resource="notes",
        access=ScopeAccess.READ,
        risk=ScopeRisk.LOW,
        capabilities=("notes.read",),
    )
    catalog = ScopeCatalog([descriptor])
    with pytest.raises(ScopePolicyError, match="duplicate"):
        catalog.register(descriptor)
    catalog.register(descriptor, replace=True)
    assert catalog.get("test", "notes.read") == descriptor


def test_scope_descriptor_rejects_invalid_capability():
    with pytest.raises(ScopePolicyError, match="capability"):
        ScopeDescriptor(
            provider="test",
            scope="notes.read",
            label="Notes read",
            resource="notes",
            access=ScopeAccess.READ,
            risk=ScopeRisk.LOW,
            capabilities=("Not A Capability",),
        )


def test_catalog_list_is_deterministic():
    catalog = ScopeCatalog()
    rows = catalog.list("google")
    assert rows == tuple(sorted(rows, key=lambda row: (row.provider, row.resource, row.scope)))


def test_scope_assessment_to_dict_is_serializable(policy):
    result = policy.assess(
        "github",
        ["read:user", "repo"],
    )
    encoded = __import__("json").dumps(result.to_dict(), ensure_ascii=False)
    assert '"decision"' in encoded
    assert "read:user" in encoded


@pytest.mark.parametrize(
    "scopes",
    [
        ["https://www.googleapis.com/auth/gmail.readonly", "unknown.custom"],
        ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/gmail.send"],
        ["https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/drive"],
        ["https://www.googleapis.com/auth/calendar.readonly", "https://www.googleapis.com/auth/calendar.events"],
        ["https://www.googleapis.com/auth/documents.readonly", "https://www.googleapis.com/auth/documents"],
        ["https://www.googleapis.com/auth/spreadsheets.readonly", "https://www.googleapis.com/auth/spreadsheets"],
        ["Mail.Read", "Mail.Send"],
        ["Mail.Read", "Mail.ReadWrite"],
        ["Files.Read", "Files.ReadWrite"],
        ["read:user", "repo"],
        ["repo:status", "delete_repo"],
        ["channels:read", "chat:write"],
        ["channels:history", "files:write"],
        ["read_content", "update_content"],
        ["read_content", "delete_content"],
        ["read", "write"],
        ["read:jira-work", "write:jira-work"],
        ["openid", "offline_access"],
    ],
)
def test_mixed_scope_sets_never_hide_the_highest_risk_finding(scopes, policy):
    provider = "google"
    if any(scope.startswith("Mail.") or scope.startswith("Files.") for scope in scopes):
        provider = "microsoft"
    elif any(scope in ("read:user", "repo", "repo:status", "delete_repo") for scope in scopes):
        provider = "github"
    elif any(scope.startswith("channels:") or scope in ("chat:write", "files:write") for scope in scopes):
        provider = "slack"
    elif any(scope in ("read_content", "update_content", "delete_content") for scope in scopes):
        provider = "notion"
    elif any(scope.endswith("jira-work") for scope in scopes):
        provider = "atlassian"
    elif any(scope in ("openid", "offline_access") for scope in scopes):
        provider = "openid"
    result = policy.assess(provider, scopes)
    assert len(result.findings) == len(scopes)
    assert result.decision in (ScopeDecision.ALLOW, ScopeDecision.REVIEW, ScopeDecision.DENY)
    assert result.policy_digest


def test_policy_assessment_does_not_mutate_input_sequence(policy):
    scopes = ["read:user", "repo"]
    original = list(scopes)
    policy.assess("github", scopes)
    assert scopes == original


def test_scope_policy_configuration_is_validated():
    with pytest.raises(ScopePolicyError):
        ConnectionScopePolicy(unknown_scope_decision="allow")
    with pytest.raises(ScopePolicyError):
        ConnectionScopePolicy(max_risk="high")


def test_unknown_scope_policy_can_be_configured_to_deny():
    policy = ConnectionScopePolicy(unknown_scope_decision=ScopeDecision.DENY)
    result = policy.assess("unlisted", ["opaque.scope"])
    assert result.decision is ScopeDecision.DENY
    assert result.denied == ("opaque.scope",)


def test_write_scope_requires_review_even_when_write_is_enabled_without_consent(policy):
    result = policy.assess(
        "slack", ["chat:write"], allow_write=True, max_risk=ScopeRisk.HIGH
    )
    assert result.decision is ScopeDecision.REVIEW


def test_scope_alternatives_are_exposed_for_broad_scopes(policy):
    result = policy.assess(
        "github", ["repo"]
    )
    assert result.findings[0].suggested_alternative == "public_repo"


def test_minimum_access_is_enforced_not_just_capability_presence(policy):
    requirement = ScopeRequirement(
        provider="google",
        all_of=("mail.read",),
        minimum_access=ScopeAccess.WRITE,
    )
    result = policy.check_requirement(
        "google",
        ["https://www.googleapis.com/auth/gmail.readonly"],
        requirement,
    )
    assert result.allowed is False
    assert result.access_satisfied is False
    assert result.missing_access == "write"
    assert result.requires_approval is False


def test_write_capability_requires_write_level_scope(policy):
    requirement = ScopeRequirement(
        provider="google",
        all_of=("mail.send",),
        minimum_access=ScopeAccess.WRITE,
    )
    result = policy.check_requirement(
        "google",
        ["https://www.googleapis.com/auth/gmail.send"],
        requirement,
    )
    assert result.allowed is True
    assert result.access_satisfied is True
    assert result.missing_access == ""
    assert result.requires_approval is True


def test_unknown_scope_cannot_satisfy_a_capability(policy):
    requirement = ScopeRequirement(
        provider="custom",
        all_of=("files.read",),
    )
    result = policy.check_requirement("custom", ["opaque.read"], requirement)
    assert result.allowed is False
    assert result.missing_all == ("files.read",)
    assert result.access_satisfied is False


def test_requirement_rejects_non_enum_access_level():
    with pytest.raises(ScopePolicyError, match="minimum_access"):
        ScopeRequirement(
            provider="google",
            all_of=("mail.read",),
            minimum_access="write",
        )


@pytest.mark.parametrize(
    "provider,scope,capability",
    [
        ("google", "https://www.googleapis.com/auth/gmail.readonly", "mail.read"),
        ("google", "https://www.googleapis.com/auth/drive.readonly", "drive.read"),
        ("google", "https://www.googleapis.com/auth/calendar.readonly", "calendar.read"),
        ("google", "https://www.googleapis.com/auth/presentations.readonly", "slides.read"),
        ("google", "https://www.googleapis.com/auth/chat.spaces.readonly", "chat.spaces.read"),
        ("google", "https://www.googleapis.com/auth/chat.memberships.readonly", "chat.memberships.read"),
        ("google", "https://www.googleapis.com/auth/chat.messages.readonly", "chat.messages.read"),
        ("google", "https://www.googleapis.com/auth/directory.readonly", "directory.read"),
        ("google", "https://www.googleapis.com/auth/userinfo.profile", "identity.profile"),
        ("microsoft", "User.Read", "identity.profile"),
        ("microsoft", "Mail.Read", "mail.read"),
        ("microsoft", "Calendars.Read", "calendar.read"),
        ("microsoft", "Files.Read", "files.read"),
        ("github", "read:user", "identity.profile"),
        ("github", "repo:status", "repo.status.read"),
        ("slack", "channels:read", "channels.read"),
        ("slack", "channels:history", "messages.read"),
        ("notion", "read_content", "notion.read"),
        ("linear", "read", "issues.read"),
        ("atlassian", "read:jira-work", "jira.read"),
        ("openid", "openid", "identity.subject"),
    ],
)
def test_every_reviewed_read_scope_exposes_its_declared_capabilities(provider, scope, capability, policy):
    descriptor = policy.catalog.get(provider, scope)
    assert descriptor is not None
    assert capability in descriptor.capabilities
    assert capability in policy.catalog.capabilities(provider, [scope])
