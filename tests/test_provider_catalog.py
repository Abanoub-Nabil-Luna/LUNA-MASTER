# -*- coding: utf-8 -*-
"""Tests for VEIO's curated provider manifests and registry drift reporting."""
from __future__ import annotations

import pytest

from modules.integration.provider_catalog import (
    build_builtin_provider_registry,
    builtin_provider_manifests,
    compare_provider_catalog,
)
from modules.integration.provider_registry import (
    EndpointKind,
    ProviderAuthMode,
    ProviderManifest,
    ProviderRisk,
    ProviderTrust,
    ProviderRegistryError,
)


def test_builtin_catalog_contains_protocol_and_supported_app_providers():
    rows = builtin_provider_manifests()
    identifiers = {item.provider_id for item in rows}
    assert {
        "mcp", "google", "slack", "notion", "linear",
        "atlassian", "asana", "github",
    } <= identifiers
    assert len(rows) == len(identifiers)


def test_builtin_catalog_is_deterministic_and_fresh_per_call():
    first = builtin_provider_manifests()
    second = builtin_provider_manifests()
    assert [item.to_dict() for item in first] == [
        item.to_dict() for item in second
    ]
    a = build_builtin_provider_registry()
    b = build_builtin_provider_registry()
    assert a.snapshot().digest == b.snapshot().digest
    assert a is not b


def test_google_manifest_has_nine_official_mcp_endpoints_and_read_scopes():
    registry = build_builtin_provider_registry()
    google = registry.resolve("google_workspace")
    assert google is not None
    assert google.auth_mode is ProviderAuthMode.MCP_OAUTH
    assert google.trust is ProviderTrust.REVIEWED
    assert google.risk is ProviderRisk.MEDIUM
    assert len(google.endpoints) == 9
    assert google.endpoint("gmail").url == "https://gmailmcp.googleapis.com/mcp/v1self"
    assert google.endpoint("drive").url == "https://drivemcp.googleapis.com/mcp/v1self"
    assert "https://www.googleapis.com/auth/gmail.readonly" in google.scopes
    assert "https://www.googleapis.com/auth/drive.readonly" in google.scopes


def test_google_manifest_does_not_advertise_write_scopes():
    registry = build_builtin_provider_registry()
    google = registry.resolve("google")
    assert google is not None
    assert not any(
        ".send" in scope or ".write" in scope or ".modify" in scope
        for scope in google.scopes
    )


@pytest.mark.parametrize(
    "provider,endpoint",
    [
        ("slack", "https://mcp.slack.com/mcp"),
        ("notion", "https://mcp.notion.com/mcp"),
        ("linear", "https://mcp.linear.app/mcp/readonly"),
        ("atlassian", "https://mcp.atlassian.com/v2/mcp"),
        ("asana", "https://mcp.asana.com/v2/mcp"),
    ],
)
def test_official_mcp_provider_endpoints_are_registered(provider, endpoint):
    manifest = build_builtin_provider_registry().resolve(provider)
    assert manifest is not None
    assert any(row.url == endpoint and row.kind is EndpointKind.MCP for row in manifest.endpoints)


def test_linear_catalog_is_explicitly_readonly():
    manifest = build_builtin_provider_registry().resolve("linear")
    assert manifest is not None
    assert manifest.risk is ProviderRisk.LOW
    assert dict(manifest.metadata)["default_access"] == "read_only"
    assert manifest.endpoint("readonly") is not None


def test_slack_catalog_requires_registered_workspace_app_consent():
    manifest = build_builtin_provider_registry().resolve("slack")
    assert manifest is not None
    assert manifest.risk is ProviderRisk.HIGH
    assert dict(manifest.metadata)["client_registration"] == "workspace_app_required"


def test_notion_catalog_documents_user_selected_content_sharing():
    manifest = build_builtin_provider_registry().resolve("notion")
    assert manifest is not None
    assert dict(manifest.metadata)["content_sharing"] == "user_selected"


def test_atlassian_and_asana_require_explicit_consent():
    registry = build_builtin_provider_registry()
    for provider in ("atlassian", "asana"):
        manifest = registry.resolve(provider)
        assert manifest is not None
        assert manifest.requires_explicit_consent is True
        assert manifest.trust is ProviderTrust.REVIEWED


def test_github_is_catalogued_as_api_key_readonly_not_fake_oauth():
    manifest = build_builtin_provider_registry().resolve("gh")
    assert manifest is not None
    assert manifest.auth_mode is ProviderAuthMode.API_KEY
    assert dict(manifest.metadata)["default_access"] == "read_only"
    assert manifest.endpoints == ()


def test_generic_mcp_entry_explains_protocol_trust_boundary():
    manifest = build_builtin_provider_registry().resolve("model_context_protocol")
    assert manifest is not None
    assert dict(manifest.metadata)["trust_boundary"] == "protocol_only"
    assert manifest.endpoints == ()


def test_builtin_catalog_manifest_urls_are_https():
    for manifest in builtin_provider_manifests():
        for endpoint in manifest.endpoints:
            assert endpoint.url.startswith("https://")
        assert not any("http://" in value for value in (
            manifest.documentation_url, manifest.homepage_url
        ))


def test_provider_catalog_contains_no_secrets_or_account_data():
    for manifest in builtin_provider_manifests():
        document = repr(manifest.to_dict()).lower()
        assert "access_token" not in document
        assert "refresh_token" not in document
        assert "client_secret_value" not in document
        assert "password" not in document


def test_registry_extra_provider_can_be_added_explicitly():
    extra = ProviderManifest(
        provider_id="example",
        display_name="Example",
        category="development",
        auth_mode=ProviderAuthMode.CUSTOM,
        trust=ProviderTrust.USER_DEFINED,
        risk=ProviderRisk.UNKNOWN,
        endpoints=(),
    )
    registry = build_builtin_provider_registry([extra])
    assert registry.resolve("example") == extra


def test_registry_extra_provider_duplicate_is_rejected():
    original = builtin_provider_manifests()[0]
    with pytest.raises(ProviderRegistryError, match="duplicate"):
        build_builtin_provider_registry([original])


def test_registry_extra_provider_wrong_type_is_rejected():
    with pytest.raises(ProviderRegistryError, match="ProviderManifest"):
        build_builtin_provider_registry(["google"])


def test_catalog_report_shows_clean_registry():
    report = compare_provider_catalog(build_builtin_provider_registry())
    assert report.builtin_count == 8
    assert report.registered_count == 8
    assert report.missing_ids == ()
    assert report.changed_ids == ()
    assert report.additional_ids == ()


def test_catalog_report_detects_missing_provider():
    registry = build_builtin_provider_registry()
    registry.remove("asana")
    report = compare_provider_catalog(registry)
    assert report.missing_ids == ("asana",)


def test_catalog_report_detects_altered_provider_manifest():
    registry = build_builtin_provider_registry()
    original = registry.resolve("linear")
    changed = ProviderManifest(
        provider_id=original.provider_id,
        display_name="Linear Changed",
        category=original.category,
        auth_mode=original.auth_mode,
        trust=original.trust,
        risk=original.risk,
        endpoints=original.endpoints,
        aliases=original.aliases,
        features=original.features,
        scopes=original.scopes,
        actions=original.actions,
        description=original.description,
        documentation_url=original.documentation_url,
        homepage_url=original.homepage_url,
        metadata=original.metadata,
    )
    registry.register(changed, replace=True)
    report = compare_provider_catalog(registry)
    assert report.changed_ids == ("linear",)


def test_catalog_report_detects_user_defined_additional_provider():
    extra = ProviderManifest(
        provider_id="my_custom",
        display_name="My Custom",
        category="custom",
        auth_mode=ProviderAuthMode.CUSTOM,
        trust=ProviderTrust.USER_DEFINED,
        risk=ProviderRisk.UNKNOWN,
        endpoints=(),
    )
    registry = build_builtin_provider_registry([extra])
    report = compare_provider_catalog(registry)
    assert report.additional_ids == ("my_custom",)
    assert report.user_defined_count == 1


def test_provider_aliases_resolve_to_canonical_manifest():
    registry = build_builtin_provider_registry()
    assert registry.resolve("gworkspace").provider_id == "google"
    assert registry.resolve("rovo").provider_id == "atlassian"
    assert registry.resolve("gh").provider_id == "github"


def test_catalog_report_serializes_without_account_credentials():
    data = compare_provider_catalog(build_builtin_provider_registry()).to_dict()
    assert data["builtin_count"] == 8
    assert "access_token" not in repr(data)
    assert "client_secret" not in repr(data)
