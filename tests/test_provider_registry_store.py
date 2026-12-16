# -*- coding: utf-8 -*-
"""Persistence and failure-safety tests for ProviderRegistryStore."""
from __future__ import annotations

import json

import pytest

from modules.integration.provider_catalog import build_builtin_provider_registry
from modules.integration.provider_registry import (
    ProviderAuthMode,
    ProviderEndpoint,
    ProviderManifest,
    ProviderRegistry,
    ProviderRegistryError,
    ProviderRisk,
    ProviderTrust,
    EndpointKind,
)
from modules.integration.provider_registry_store import (
    STORE_FORMAT,
    ProviderRegistryStore,
    ProviderRegistryStoreError,
)


def _custom_manifest(provider_id="local_tools"):
    return ProviderManifest(
        provider_id=provider_id,
        display_name="Local Tools",
        category="productivity",
        auth_mode=ProviderAuthMode.CUSTOM,
        trust=ProviderTrust.USER_DEFINED,
        risk=ProviderRisk.MEDIUM,
        endpoints=(
            ProviderEndpoint(
                key="mcp",
                url="https://tools.example.test/mcp",
                kind=EndpointKind.MCP,
                label="Tools",
            ),
        ),
        description="User-created public provider metadata.",
    )


def test_missing_file_load_returns_an_empty_registry(tmp_path):
    store = ProviderRegistryStore(tmp_path / "providers.json")
    registry = store.load()
    assert isinstance(registry, ProviderRegistry)
    assert registry.list() == ()


def test_load_or_create_seeds_curated_provider_catalog(tmp_path):
    path = tmp_path / "providers.json"
    store = ProviderRegistryStore(path)
    registry = store.load_or_create(build_builtin_provider_registry())
    assert registry.resolve("google") is not None
    assert registry.resolve("linear") is not None
    assert path.is_file()


def test_load_or_create_round_trips_same_manifest_digest(tmp_path):
    path = tmp_path / "providers.json"
    original = build_builtin_provider_registry()
    store = ProviderRegistryStore(path)
    store.load_or_create(original)
    restored = store.load()
    assert restored.snapshot().digest == original.snapshot().digest
    assert restored.list() == original.list()


def test_save_and_load_persist_public_provider_manifest(tmp_path):
    path = tmp_path / "providers.json"
    store = ProviderRegistryStore(path)
    registry = ProviderRegistry([_custom_manifest()])
    digest = store.save(registry)
    restored = store.load()
    assert restored.resolve("local_tools").display_name == "Local Tools"
    assert restored.snapshot().digest == digest


def test_expected_digest_provides_compare_and_swap_protection(tmp_path):
    store = ProviderRegistryStore(tmp_path / "providers.json")
    original = build_builtin_provider_registry()
    original_digest = store.save(original)
    updated = ProviderRegistry.from_document(original.export_document())
    updated.register(_custom_manifest())
    store.save(updated, expected_digest=original_digest)
    with pytest.raises(ProviderRegistryStoreError, match="changed since it was read"):
        store.save(original, expected_digest=original_digest)


def test_expected_empty_digest_allows_initial_creation_only_once(tmp_path):
    store = ProviderRegistryStore(tmp_path / "providers.json")
    empty = ProviderRegistry()
    store.save(empty, expected_digest="")
    with pytest.raises(ProviderRegistryStoreError):
        store.save(build_builtin_provider_registry(), expected_digest="")


def test_update_mutator_commits_candidate_and_persists(tmp_path):
    path = tmp_path / "providers.json"
    store = ProviderRegistryStore(path)
    seeded = store.load_or_create(build_builtin_provider_registry())
    candidate, generation = store.update(
        lambda registry: registry.register(_custom_manifest())
    )
    assert generation == seeded.snapshot().version + 1
    assert candidate.resolve("local_tools") is not None
    assert store.load().resolve("local_tools") is not None


def test_failed_update_does_not_persist_partial_registry_changes(tmp_path):
    path = tmp_path / "providers.json"
    store = ProviderRegistryStore(path)
    original = store.load_or_create(build_builtin_provider_registry())
    digest = original.snapshot().digest

    def fail(registry):
        registry.register(_custom_manifest())
        raise RuntimeError("cancel update")

    with pytest.raises(RuntimeError, match="cancel update"):
        store.update(fail)
    assert store.load().snapshot().digest == digest
    assert store.load().resolve("local_tools") is None


def test_corrupt_store_fails_closed_and_is_not_reset(tmp_path):
    path = tmp_path / "providers.json"
    path.write_text("{not-json", encoding="utf-8")
    store = ProviderRegistryStore(path)
    with pytest.raises(ProviderRegistryStoreError):
        store.load()
    with pytest.raises(ProviderRegistryStoreError):
        store.load_or_create(build_builtin_provider_registry())
    assert path.read_text(encoding="utf-8") == "{not-json"


@pytest.mark.parametrize(
    "document",
    [
        {},
        {"format": "other", "registry": {}},
        {"format": STORE_FORMAT, "registry": []},
        {"format": STORE_FORMAT, "registry": {"version": 1, "providers": [], "digest": "bad"}},
    ],
)
def test_unsupported_or_malformed_documents_fail_closed(tmp_path, document):
    path = tmp_path / "providers.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ProviderRegistryStoreError):
        ProviderRegistryStore(path).load()


def test_store_rejects_oversized_registry_file(tmp_path):
    path = tmp_path / "providers.json"
    path.write_bytes(b"x" * (2 * 1024 * 1024 + 1))
    with pytest.raises(ProviderRegistryStoreError, match="size limit"):
        ProviderRegistryStore(path).load()


def test_store_path_traversal_is_rejected(tmp_path):
    path = tmp_path / ".." / "escape.json"
    store = ProviderRegistryStore(path)
    with pytest.raises(ProviderRegistryStoreError):
        store.load_or_create(ProviderRegistry())


def test_store_rejects_symlinked_parent_when_supported(tmp_path):
    target = tmp_path / "real"
    target.mkdir()
    link = tmp_path / "linked"
    try:
        link.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlinks are not available on this platform")
    store = ProviderRegistryStore(link / "providers.json")
    with pytest.raises(ProviderRegistryStoreError, match="symbolic link"):
        store.load()


def test_saved_registry_file_contains_public_metadata_only(tmp_path):
    path = tmp_path / "providers.json"
    store = ProviderRegistryStore(path)
    store.save(build_builtin_provider_registry())
    raw = path.read_text(encoding="utf-8").lower()
    assert "access_token" not in raw
    assert "refresh_token" not in raw
    assert "client_secret" not in raw
    assert "authorization_code" not in raw


def test_registry_store_rejects_invalid_factory(tmp_path):
    with pytest.raises(ProviderRegistryStoreError, match="registry_factory"):
        ProviderRegistryStore(tmp_path / "providers.json", registry_factory="not callable")


def test_load_or_create_factory_is_used_once_for_missing_file(tmp_path):
    calls = []
    store = ProviderRegistryStore(
        tmp_path / "providers.json",
        registry_factory=lambda: calls.append(True) or build_builtin_provider_registry(),
    )
    registry = store.load_or_create()
    assert registry.resolve("google") is not None
    assert calls == [True]
    restored = store.load_or_create()
    assert restored.resolve("google") is not None
    assert calls == [True]


def test_second_instance_observes_registry_update(tmp_path):
    path = tmp_path / "providers.json"
    first = ProviderRegistryStore(path)
    second = ProviderRegistryStore(path)
    first.save(build_builtin_provider_registry())
    candidate = second.load()
    candidate.register(_custom_manifest())
    second.save(candidate)
    assert first.load().resolve("local_tools") is not None


def test_invalid_registry_object_is_not_saved(tmp_path):
    store = ProviderRegistryStore(tmp_path / "providers.json")
    with pytest.raises(ProviderRegistryStoreError):
        store.save({"providers": []})


def test_provider_registry_round_trip_preserves_generation(tmp_path):
    store = ProviderRegistryStore(tmp_path / "providers.json")
    registry = build_builtin_provider_registry()
    registry.register(_custom_manifest())
    store.save(registry)
    loaded = store.load()
    assert loaded.snapshot().version == registry.snapshot().version
    assert loaded.snapshot().digest == registry.snapshot().digest
