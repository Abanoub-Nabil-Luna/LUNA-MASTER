# -*- coding: utf-8 -*-
"""Tests for the versioned VEIO Artifact Workspace."""
from __future__ import annotations

from pathlib import Path

import pytest

import modules.core.features.veio_artifact_workspace as artifact_workspace_module

from modules.core.features.veio_artifact_workspace import (
    ArtifactWorkspaceError,
    ArtifactWorkspaceStore,
)
from modules.core.features.veio_project_workspace import ProjectWorkspaceStore


def make_store(tmp_path: Path, *, project_store=None) -> ArtifactWorkspaceStore:
    return ArtifactWorkspaceStore(tmp_path / "veio-data", project_store=project_store)


def test_create_artifact_stores_initial_version(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Research notes", "markdown", "# Findings")
    assert artifact["current_version"] == 1
    assert artifact["content_policy"] == "inert_source_only"
    result = store.get_artifact(artifact["id"])
    assert result["content"] == "# Findings"
    assert result["selected_version"] == 1


def test_update_appends_immutable_version(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Draft", "markdown", "version one")
    updated = store.update_artifact(
        artifact["id"], "version two", expected_version=1, note="Reviewed"
    )
    assert updated["current_version"] == 2
    assert store.get_artifact(artifact["id"], version=1)["content"] == "version one"
    assert store.get_artifact(artifact["id"], version=2)["content"] == "version two"


def test_stale_editor_is_rejected(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Draft", "text", "one")
    store.update_artifact(artifact["id"], "two", expected_version=1)
    with pytest.raises(ArtifactWorkspaceError):
        store.update_artifact(artifact["id"], "stale edit", expected_version=1)


def test_restore_appends_old_content_as_new_version(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Draft", "markdown", "original")
    store.update_artifact(artifact["id"], "changed", expected_version=1)
    restored = store.restore_version(
        artifact["id"], 1, expected_version=2, note="Undo change"
    )
    assert restored["current_version"] == 3
    assert store.get_artifact(artifact["id"])["content"] == "original"
    assert store.get_artifact(artifact["id"], version=2)["content"] == "changed"


def test_json_artifact_requires_valid_json(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ArtifactWorkspaceError):
        store.create_artifact("Bad JSON", "json", "{invalid")
    good = store.create_artifact("Good JSON", "json", '{"ok": true}')
    assert store.get_artifact(good["id"])["content"] == '{"ok": true}'


def test_unknown_artifact_type_is_rejected(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ArtifactWorkspaceError):
        store.create_artifact("Unknown", "exe", "binary")


def test_content_size_is_bounded(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ArtifactWorkspaceError):
        store.create_artifact("Too big", "text", "x" * (2 * 1024 * 1024 + 1))


def test_html_is_stored_as_inert_source_not_rendered(tmp_path):
    store = make_store(tmp_path)
    source = "<script>window.__executed = true</script><h1>Hello</h1>"
    artifact = store.create_artifact("HTML draft", "html", source)
    result = store.get_artifact(artifact["id"])
    assert result["content"] == source
    assert result["content_policy"] == "inert_source_only"


def test_project_artifacts_are_scoped(tmp_path):
    project_store = ProjectWorkspaceStore(tmp_path / "projects")
    project = project_store.create_project("Research")
    store = make_store(tmp_path, project_store=project_store)
    artifact = store.create_artifact(
        "Evidence table", "csv", "claim,source\nA,example.org",
        project_id=project["id"],
    )
    assert artifact["project_id"] == project["id"]
    assert store.list_artifacts(project_id=project["id"])[0]["id"] == artifact["id"]
    assert store.list_artifacts(project_id="another-project") == []


def test_project_id_requires_existing_workspace_store(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ArtifactWorkspaceError):
        store.create_artifact("Orphan", "text", "content", project_id="project-x")


def test_archive_hides_and_blocks_edits(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Archived", "text", "draft")
    store.archive_artifact(artifact["id"])
    assert store.list_artifacts() == []
    assert len(store.list_artifacts(include_archived=True)) == 1
    with pytest.raises(ArtifactWorkspaceError):
        store.update_artifact(artifact["id"], "changed", expected_version=1)
    store.archive_artifact(artifact["id"], archived=False)
    assert len(store.list_artifacts()) == 1


def test_language_and_title_are_bounded(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ArtifactWorkspaceError):
        store.create_artifact("", "code", "print(1)")
    with pytest.raises(ArtifactWorkspaceError):
        store.create_artifact("x" * 161, "code", "print(1)")
    with pytest.raises(ArtifactWorkspaceError):
        store.create_artifact("Script", "code", "print(1)", language="x" * 61)


def test_version_hash_matches_saved_content(tmp_path):
    import hashlib

    store = make_store(tmp_path)
    artifact = store.create_artifact("Hash", "text", "content")
    expected = hashlib.sha256(b"content").hexdigest()
    assert artifact["versions"][0]["sha256"] == expected


def test_invalid_artifact_id_is_rejected(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ArtifactWorkspaceError):
        store.get_artifact("../outside")


def test_version_note_is_recorded(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Notes", "text", "first")
    updated = store.update_artifact(
        artifact["id"], "second", expected_version=1, note="Approved correction"
    )
    assert updated["versions"][1]["note"] == "Approved correction"


def test_content_hash_changes_between_versions(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Hash history", "text", "first")
    updated = store.update_artifact(artifact["id"], "second", expected_version=1)
    assert updated["versions"][0]["sha256"] != updated["versions"][1]["sha256"]


def test_missing_version_is_rejected(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Missing", "text", "one")
    with pytest.raises(ArtifactWorkspaceError):
        store.get_artifact(artifact["id"], version=2)


def test_include_content_false_returns_metadata_only(tmp_path):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Metadata", "text", "do not return")
    result = store.get_artifact(artifact["id"], include_content=False)
    assert result["content"] is None
    assert result["current_version"] == 1


def test_reparse_artifact_root_is_rejected(tmp_path, monkeypatch):
    root = tmp_path / "redirected-artifacts"
    monkeypatch.setattr(
        artifact_workspace_module,
        "has_reparse_component",
        lambda candidate: Path(candidate) == root,
    )
    with pytest.raises(ArtifactWorkspaceError, match="redirected"):
        ArtifactWorkspaceStore(root)


def test_reparse_artifact_directory_is_rejected(tmp_path, monkeypatch):
    store = make_store(tmp_path)
    artifact = store.create_artifact("Protected", "text", "safe")
    artifact_dir = store.artifacts_root / artifact["id"]
    monkeypatch.setattr(
        artifact_workspace_module,
        "has_reparse_component",
        lambda candidate: Path(candidate) == artifact_dir,
    )
    with pytest.raises(ArtifactWorkspaceError, match="redirected"):
        store.get_artifact(artifact["id"])


def test_artifact_manifest_read_is_bounded_after_stat_check(tmp_path, monkeypatch):
    import io
    import modules.core.features.veio_artifact_workspace as artifact_module

    store = make_store(tmp_path)
    artifact = store.create_artifact("Bounded manifest", "text", "content")
    manifest = store.artifacts_root / artifact["id"] / "manifest.json"
    original_open = Path.open

    def oversized_open(path, mode="r", *args, **kwargs):
        if Path(path) == manifest and mode == "rb":
            return io.BytesIO(b" " * (artifact_module.MAX_MANIFEST_BYTES + 1))
        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", oversized_open)
    with pytest.raises(ArtifactWorkspaceError, match="size limit"):
        store.get_artifact(artifact["id"])


def test_artifact_version_read_is_bounded_during_read(tmp_path, monkeypatch):
    import io
    import modules.core.features.veio_artifact_workspace as artifact_module

    store = make_store(tmp_path)
    artifact = store.create_artifact("Bounded version", "text", "content")
    version_path = (
        store.artifacts_root / artifact["id"] / "versions" / "v000001.txt"
    )
    original_open = Path.open

    def oversized_open(path, mode="r", *args, **kwargs):
        if Path(path) == version_path and mode == "rb":
            return io.BytesIO(b"x" * (artifact_module.MAX_CONTENT_BYTES + 1))
        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", oversized_open)
    with pytest.raises(ArtifactWorkspaceError, match="size limit"):
        store.get_artifact(artifact["id"])
