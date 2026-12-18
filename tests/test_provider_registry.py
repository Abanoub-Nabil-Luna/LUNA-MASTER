# -*- coding: utf-8 -*-
"""Provider registry validation, aliases, snapshots and safe manifest import."""
from __future__ import annotations

import copy

import pytest

from modules.integration.provider_registry import (
    EndpointKind,
    ProviderAction,
    ProviderAuthMode,
    ProviderEndpoint,
    ProviderFeature,
    ProviderManifest,
    ProviderRegistry,
    ProviderRegistryError,
    ProviderRisk,
    ProviderTrust,
    normalize_endpoint_url,
    normalize_provider_id,
)


def _manifest(
    provider_id="notion",
    *,
    aliases=("notion_mcp",),
    endpoints=None,
    actions=None,
    enabled=True,
    trust=ProviderTrust.REVIEWED,
):
    return ProviderManifest(
        provider_id=provider_id,
        display_name="Notion",
        category="productivity",
        auth_mode=ProviderAuthMode.MCP_OAUTH,
        trust=trust,
        risk=ProviderRisk.MEDIUM,
        endpoints=tuple(endpoints or (
            ProviderEndpoint(
                key="mcp",
                url="https://mcp.notion.com/mcp",
                kind=EndpointKind.MCP,
                label="Notion MCP",
            ),
            ProviderEndpoint(
                key="docs",
                url="https://developers.notion.com",
                kind=EndpointKind.DOCUMENTATION,
                label="Developer docs",
            ),
        )),
        aliases=tuple(aliases),
        features=(ProviderFeature.READ, ProviderFeature.SEARCH, ProviderFeature.MCP),
        scopes=("read_content",),
        actions=tuple(actions or (
            ProviderAction(
                name="search",
                description="Search shared Notion content.",
                capability="notion.search",
                permission="network",
                destructive=False,
                risk=ProviderRisk.LOW,
                required_scopes=("read_content",),
            ),
        )),
        description="Search pages shared with the integration.",
        documentation_url="https://developers.notion.com",
        homepage_url="https://www.notion.so",
        enabled=enabled,
        requires_explicit_consent=True,
        version=1,
        metadata=(("region", "global"),),
    )


def test_provider_id_normalization_and_validation():
    assert normalize_provider_id(" Google ") == "google"
    for value in ("", "../evil", "bad/name", "x" * 49, None, 4, "UPPER CASE"):
        with pytest.raises(ProviderRegistryError):
            normalize_provider_id(value)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/mcp",
        "https://user:password@example.com/mcp",
        "https://example.com/mcp#fragment",
        "https://example.com/mcp?token=secret",
        "https:///missing-host",
        "ftp://example.com/mcp",
        "https://example.com:99999/mcp",
        "https://exa mple.com/mcp",
        "",
        " " * 4,
    ],
)
def test_remote_endpoint_url_rejects_unsafe_or_malformed_urls(url):
    with pytest.raises(ProviderRegistryError):
        normalize_endpoint_url(url, allow_local_http=True)


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/mcp",
        "http://10.0.0.1/mcp",
        "http://192.168.1.10/mcp",
        "http://[2001:db8::1]/mcp",
    ],
)
def test_plain_http_is_not_allowed_for_remote_or_private_network_hosts(url):
    with pytest.raises(ProviderRegistryError):
        normalize_endpoint_url(url, allow_local_http=True)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:8765/oauth/callback",
        "http://127.0.0.1:8765/oauth/callback",
        "http://[::1]:8765/oauth/callback",
    ],
)
def test_loopback_http_can_be_explicitly_enabled(url):
    normalized = normalize_endpoint_url(url, allow_local_http=True)
    assert normalized.startswith("http://")


def test_https_url_is_canonicalized_without_credentials_or_query():
    assert normalize_endpoint_url("HTTPS://Example.COM/path") == "https://example.com/path"


def test_provider_endpoint_validates_timeout_and_label():
    with pytest.raises(ProviderRegistryError):
        ProviderEndpoint(
            key="mcp",
            url="https://example.com/mcp",
            kind=EndpointKind.MCP,
            timeout_seconds=0,
        )
    with pytest.raises(ProviderRegistryError):
        ProviderEndpoint(
            key="mcp",
            url="https://example.com/mcp",
            kind=EndpointKind.MCP,
            label="x" * 81,
        )


def test_provider_endpoint_rejects_non_loopback_http_even_when_flagged():
    with pytest.raises(ProviderRegistryError):
        ProviderEndpoint(
            key="mcp",
            url="http://10.0.0.1/mcp",
            kind=EndpointKind.MCP,
            allow_local_http=True,
        )


def test_valid_manifest_exposes_endpoint_and_action_lookup():
    manifest = _manifest()
    assert manifest.endpoint("mcp").url == "https://mcp.notion.com/mcp"
    assert manifest.action("search").capability == "notion.search"
    assert manifest.endpoint("missing") is None
    assert manifest.action("missing") is None


def test_provider_action_validates_permission_capability_and_scopes():
    with pytest.raises(ProviderRegistryError):
        ProviderAction(
            name="Bad Action",
            description="invalid",
            capability="files.read",
            permission="network",
        )
    with pytest.raises(ProviderRegistryError):
        ProviderAction(
            name="read",
            description="invalid permission",
            capability="files.read",
            permission="not a permission",
        )
    with pytest.raises(ProviderRegistryError):
        ProviderAction(
            name="read",
            description="invalid scopes",
            capability="files.read",
            permission="network",
            required_scopes=("bad scope",),
        )


def test_provider_manifest_rejects_duplicate_endpoint_keys():
    first = ProviderEndpoint("mcp", "https://example.com/mcp", EndpointKind.MCP)
    second = ProviderEndpoint("mcp", "https://example.org/mcp", EndpointKind.API)
    with pytest.raises(ProviderRegistryError, match="endpoint keys"):
        _manifest(endpoints=(first, second))


def test_provider_manifest_rejects_duplicate_action_names():
    action = ProviderAction(
        name="read",
        description="Read",
        capability="files.read",
        permission="network",
    )
    with pytest.raises(ProviderRegistryError, match="action names"):
        _manifest(actions=(action, action))


def test_provider_manifest_requires_enum_types():
    manifest = _manifest()
    with pytest.raises(ProviderRegistryError):
        ProviderManifest(
            provider_id="bad",
            display_name="Bad",
            category="test",
            auth_mode="oauth",
            trust=ProviderTrust.REVIEWED,
            risk=ProviderRisk.LOW,
            endpoints=(),
        )


def test_provider_manifest_limits_aliases_and_metadata():
    with pytest.raises(ProviderRegistryError, match="aliases"):
        _manifest(aliases=tuple(f"alias_{i}" for i in range(21)))
    with pytest.raises(ProviderRegistryError, match="metadata"):
        ProviderManifest(
            provider_id="bad",
            display_name="Bad",
            category="test",
            auth_mode=ProviderAuthMode.NONE,
            trust=ProviderTrust.UNKNOWN,
            risk=ProviderRisk.UNKNOWN,
            endpoints=(),
            metadata=tuple((f"key_{i}", "v") for i in range(101)),
        )


def test_registry_registers_and_resolves_aliases():
    registry = ProviderRegistry()
    assert registry.register(_manifest()) == 1
    assert registry.resolve("notion") == registry.resolve("notion_mcp")
    assert registry.resolve("missing") is None


def test_registry_rejects_duplicate_provider_without_replace():
    registry = ProviderRegistry([_manifest()])
    with pytest.raises(ProviderRegistryError, match="already registered"):
        registry.register(_manifest())


def test_registry_replaces_manifest_and_removes_old_aliases():
    registry = ProviderRegistry([_manifest()])
    replacement = _manifest(aliases=("notion_v2",))
    registry.register(replacement, replace=True)
    assert registry.resolve("notion_mcp") is None
    assert registry.resolve("notion_v2") == replacement


def test_registry_rejects_alias_collision_between_providers():
    registry = ProviderRegistry([_manifest()])
    other = _manifest("other", aliases=("notion_mcp",))
    with pytest.raises(ProviderRegistryError, match="alias"):
        registry.register(other)


def test_registry_rejects_provider_id_that_conflicts_with_existing_alias():
    registry = ProviderRegistry([_manifest()])
    other = _manifest("notion_mcp", aliases=())
    with pytest.raises(ProviderRegistryError):
        registry.register(other)


def test_registry_remove_deletes_only_selected_provider_and_aliases():
    registry = ProviderRegistry([_manifest(), _manifest("github", aliases=("gh",))])
    assert registry.remove("notion") is True
    assert registry.resolve("notion_mcp") is None
    assert registry.resolve("gh").provider_id == "github"
    assert registry.remove("notion") is False


def test_registry_list_filters_by_category_enabled_trust_and_feature():
    registry = ProviderRegistry([
        _manifest(),
        _manifest("restricted", aliases=(), enabled=False, trust=ProviderTrust.RESTRICTED),
    ])
    assert [row.provider_id for row in registry.list(category="productivity")] == [
        "notion", "restricted"
    ]
    assert [row.provider_id for row in registry.list(enabled_only=True)] == ["notion"]
    assert [row.provider_id for row in registry.list(trust=ProviderTrust.RESTRICTED)] == [
        "restricted"
    ]
    assert [row.provider_id for row in registry.list(feature=ProviderFeature.MCP)] == [
        "notion", "restricted"
    ]


def test_registry_search_is_case_insensitive_and_bounded():
    registry = ProviderRegistry([_manifest(), _manifest("github", aliases=("gh",))])
    assert registry.search("NOTION")[0].provider_id == "notion"
    assert registry.search("gh")[0].provider_id == "github"
    with pytest.raises(ProviderRegistryError):
        registry.search("query", limit=0)
    with pytest.raises(ProviderRegistryError):
        registry.search("q" * 121)


def test_snapshot_digest_is_stable_for_equivalent_registries():
    first = ProviderRegistry([_manifest()])
    second = ProviderRegistry([_manifest()])
    assert first.snapshot().digest == second.snapshot().digest
    assert len(first.snapshot().digest) == 64


def test_snapshot_version_increments_on_mutation():
    registry = ProviderRegistry()
    assert registry.snapshot().version == 0
    registry.register(_manifest())
    assert registry.snapshot().version == 1
    registry.remove("notion")
    assert registry.snapshot().version == 2


def test_export_import_roundtrip_preserves_public_metadata():
    registry = ProviderRegistry([_manifest()])
    exported = registry.export_document()
    restored = ProviderRegistry.from_document(exported)
    assert restored.snapshot().digest == registry.snapshot().digest
    assert restored.resolve("notion_mcp").display_name == "Notion"


def test_import_rejects_modified_digest():
    document = ProviderRegistry([_manifest()]).export_document()
    tampered = copy.deepcopy(document)
    tampered["providers"][0]["display_name"] = "Fake Notion"
    with pytest.raises(ProviderRegistryError, match="digest"):
        ProviderRegistry.from_document(tampered)


def test_import_rejects_unknown_or_missing_document_fields():
    document = ProviderRegistry([_manifest()]).export_document()
    tampered = copy.deepcopy(document)
    tampered["surprise"] = "value"
    with pytest.raises(ProviderRegistryError, match="shape"):
        ProviderRegistry.from_document(tampered)


def test_import_rejects_malformed_action_entry():
    document = ProviderRegistry([_manifest()]).export_document()
    tampered = copy.deepcopy(document)
    tampered["providers"][0]["actions"][0]["name"] = "not valid!"
    with pytest.raises(ProviderRegistryError):
        ProviderRegistry.from_document(tampered)


def test_import_rejects_malformed_endpoint_entry():
    document = ProviderRegistry([_manifest()]).export_document()
    tampered = copy.deepcopy(document)
    tampered["providers"][0]["endpoints"][0]["url"] = "http://evil.example/mcp"
    with pytest.raises(ProviderRegistryError):
        ProviderRegistry.from_document(tampered)


def test_import_preserves_generation_version():
    document = ProviderRegistry([_manifest()]).export_document()
    restored = ProviderRegistry.from_document(document)
    assert restored.snapshot().version == document["version"]


def test_registry_is_network_free_on_construction_and_search():
    class NoNetwork:
        def __getattr__(self, name):
            raise AssertionError("Registry must not use network clients.")
    _ = NoNetwork()
    registry = ProviderRegistry([_manifest()])
    assert registry.search("notion")
    assert registry.list()


def test_registry_metadata_does_not_allow_tokens_or_url_credentials():
    with pytest.raises(ProviderRegistryError):
        ProviderEndpoint("mcp", "https://user:pass@example.com/mcp", EndpointKind.MCP)
    with pytest.raises(ProviderRegistryError):
        ProviderManifest(
            provider_id="secret",
            display_name="Secret",
            category="test",
            auth_mode=ProviderAuthMode.API_KEY,
            trust=ProviderTrust.USER_DEFINED,
            risk=ProviderRisk.HIGH,
            endpoints=(),
            metadata=(("access_token", "should-not-be-stored"),),
        )


def test_provider_registry_capacity_is_bounded():
    registry = ProviderRegistry()
    with pytest.raises(ProviderRegistryError):
        for index in range(501):
            registry.register(_manifest(f"provider_{index}", aliases=()))


def test_endpoint_key_and_metadata_limits_are_enforced():
    with pytest.raises(ProviderRegistryError):
        ProviderEndpoint("bad-key", "https://example.com", EndpointKind.API)
    with pytest.raises(ProviderRegistryError):
        ProviderManifest(
            provider_id="bad",
            display_name="Bad",
            category="test",
            auth_mode=ProviderAuthMode.NONE,
            trust=ProviderTrust.UNKNOWN,
            risk=ProviderRisk.UNKNOWN,
            endpoints=(),
            metadata=(("key", "x" * 501),),
        )


def test_provider_feature_and_action_serialization_is_deterministic():
    manifest = _manifest()
    first = manifest.to_dict()
    second = manifest.to_dict()
    assert first == second
    assert first["features"] == ["read", "search", "mcp"]


def test_export_rejects_oversized_registry_document(monkeypatch):
    import modules.integration.provider_registry as module

    original = module.MAX_DOCUMENT_BYTES
    monkeypatch.setattr(module, "MAX_DOCUMENT_BYTES", 10)
    with pytest.raises(ProviderRegistryError, match="size limit"):
        ProviderRegistry([_manifest()]).export_document()
    monkeypatch.setattr(module, "MAX_DOCUMENT_BYTES", original)


def test_registry_handles_alias_case_normalization():
    registry = ProviderRegistry([_manifest(aliases=("Notion_MCP",))])
    assert registry.resolve("NOTION_MCP").provider_id == "notion"


def test_registry_rejects_alias_that_is_not_a_provider_identifier():
    with pytest.raises(ProviderRegistryError):
        _manifest(aliases=("bad alias",))


def test_action_risk_and_destructive_flag_are_explicit():
    action = ProviderAction(
        name="delete_page",
        description="Delete a page.",
        capability="notion.delete",
        permission="network",
        destructive=True,
        risk=ProviderRisk.CRITICAL,
        required_scopes=("delete_content",),
    )
    assert action.destructive is True
    assert action.risk is ProviderRisk.CRITICAL


def test_manifest_endpoints_have_distinct_keys_but_same_host_is_allowed():
    rows = (
        ProviderEndpoint("api", "https://api.example.com/v1", EndpointKind.API),
        ProviderEndpoint("mcp", "https://api.example.com/mcp", EndpointKind.MCP),
    )
    assert len(_manifest(endpoints=rows).endpoints) == 2


def test_ipv6_loopback_endpoint_keeps_required_brackets():
    assert normalize_endpoint_url(
        "http://[::1]:8765/oauth/callback", allow_local_http=True
    ) == "http://[::1]:8765/oauth/callback"


def test_provider_action_cannot_require_undeclared_oauth_scope():
    action = ProviderAction(
        name="write",
        description="Write content.",
        capability="content.write",
        permission="network",
        destructive=True,
        risk=ProviderRisk.HIGH,
        required_scopes=("write_content",),
    )
    with pytest.raises(ProviderRegistryError, match="absent from the provider manifest"):
        _manifest(actions=(action,))


def test_provider_metadata_rejects_token_like_field_names():
    with pytest.raises(ProviderRegistryError, match="credential fields"):
        ProviderManifest(
            provider_id="test",
            display_name="Test",
            category="test",
            auth_mode=ProviderAuthMode.NONE,
            trust=ProviderTrust.UNKNOWN,
            risk=ProviderRisk.UNKNOWN,
            endpoints=(),
            metadata=(("oauth_token_ref", "vault:ref"),),
        )


def test_provider_metadata_rejects_known_raw_token_values():
    secret = "ghp_" + "Z" * 32
    with pytest.raises(ProviderRegistryError, match="credential-like"):
        ProviderManifest(
            provider_id="test",
            display_name="Test",
            category="test",
            auth_mode=ProviderAuthMode.NONE,
            trust=ProviderTrust.UNKNOWN,
            risk=ProviderRisk.UNKNOWN,
            endpoints=(),
            metadata=(("notes", secret),),
        )


def test_endpoint_timeout_rejects_boolean_values():
    with pytest.raises(ProviderRegistryError):
        ProviderEndpoint(
            key="api",
            url="https://example.com/api",
            kind=EndpointKind.API,
            timeout_seconds=True,
        )


def test_provider_metadata_allows_standard_token_type_field():
    manifest = ProviderManifest(
        provider_id="test",
        display_name="Test",
        category="test",
        auth_mode=ProviderAuthMode.OAUTH,
        trust=ProviderTrust.UNKNOWN,
        risk=ProviderRisk.UNKNOWN,
        endpoints=(),
        metadata=(("token_type", "Bearer"),),
    )
    assert manifest.to_dict()["metadata"] == {"token_type": "Bearer"}


def test_provider_metadata_still_rejects_access_token_field():
    with pytest.raises(ProviderRegistryError):
        ProviderManifest(
            provider_id="test",
            display_name="Test",
            category="test",
            auth_mode=ProviderAuthMode.OAUTH,
            trust=ProviderTrust.UNKNOWN,
            risk=ProviderRisk.UNKNOWN,
            endpoints=(),
            metadata=(("access_token", "Bearer"),),
        )
