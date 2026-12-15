# -*- coding: utf-8 -*-
"""Tests for isolated VEIO Project Workspaces."""
from __future__ import annotations

from pathlib import Path

import pytest

import modules.core.features.veio_project_workspace as project_workspace_module

from modules.core.features.veio_project_workspace import (
    ProjectWorkspaceError,
    ProjectWorkspaceStore,
)


def make_store(tmp_path: Path) -> ProjectWorkspaceStore:
    return ProjectWorkspaceStore(tmp_path / "veio-data")


def test_create_project_has_isolated_context_and_memory_namespace(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project(
        "VEIO",
        description="Desktop assistant",
        instructions="Use this project's documents only.",
        tags=["desktop", "assistant"],
        skill_ids=["research"],
    )
    assert project["id"].startswith("project-")
    assert project["status"] == "active"
    assert project["memory_namespace"] == f"project:{project['id']}"
    assert project["instructions"] == "Use this project's documents only."
    assert (tmp_path / "veio-data" / "projects" / project["id"] / "attachments").is_dir()


def test_projects_are_isolated(tmp_path):
    store = make_store(tmp_path)
    first = store.create_project("Project One", instructions="One")
    second = store.create_project("Project Two", instructions="Two")
    store.add_conversation(first["id"], "chat-one")
    assert store.get_project(first["id"])["conversation_ids"] == ["chat-one"]
    assert store.get_project(second["id"])["conversation_ids"] == []


def test_project_catalog_hides_archived_by_default(tmp_path):
    store = make_store(tmp_path)
    active = store.create_project("Active")
    archived = store.create_project("Archived")
    store.update_project(archived["id"], status="archived")
    assert [p["id"] for p in store.list_projects()] == [active["id"]]
    assert len(store.list_projects(include_archived=True)) == 2


def test_update_project_validates_status_and_fields(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("Initial")
    updated = store.update_project(project["id"], name="Renamed", status="paused")
    assert updated["name"] == "Renamed"
    assert updated["status"] == "paused"
    with pytest.raises(ProjectWorkspaceError):
        store.update_project(project["id"], status="running")
    with pytest.raises(ProjectWorkspaceError):
        store.update_project(project["id"], unknown_field="value")


def test_instruction_and_name_limits(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(ProjectWorkspaceError):
        store.create_project(" " * 3)
    with pytest.raises(ProjectWorkspaceError):
        store.create_project("x" * 121)
    project = store.create_project("Allowed")
    with pytest.raises(ProjectWorkspaceError):
        store.update_project(project["id"], instructions="x" * 20_001)


def test_conversation_ids_are_bounded_and_deduplicated(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("Chats")
    store.add_conversation(project["id"], "conversation-1")
    store.add_conversation(project["id"], "conversation-1")
    assert store.get_project(project["id"])["conversation_ids"] == ["conversation-1"]
    with pytest.raises(ProjectWorkspaceError):
        store.add_conversation(project["id"], "bad\nid")


def test_links_accept_http_and_https_only(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("Links")
    store.add_link(project["id"], "https://example.com/docs#section", label="Docs")
    links = store.get_project(project["id"])["links"]
    assert links[0]["url"] == "https://example.com/docs"
    for bad in (
        "file:///C:/secret.txt",
        "javascript:alert(1)",
        "https://user:password@example.com",
        "not-a-url",
    ):
        with pytest.raises(ProjectWorkspaceError):
            store.add_link(project["id"], bad)


def test_attachment_copy_is_explicit_and_scoped(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("Files")
    source = tmp_path / "notes.txt"
    source.write_text("project notes", encoding="utf-8")
    updated = store.add_attachment(project["id"], source)
    record = updated["attachments"][0]
    destination = (
        tmp_path / "veio-data" / "projects" / project["id"] / record["relative_path"]
    )
    assert destination.read_text(encoding="utf-8") == "project notes"
    assert record["size_bytes"] == len("project notes")


def test_attachment_replace_requires_explicit_flag(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("Replace")
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("first", encoding="utf-8")
    second.write_text("second", encoding="utf-8")
    store.add_attachment(project["id"], first, filename="notes.txt")
    with pytest.raises(ProjectWorkspaceError):
        store.add_attachment(project["id"], second, filename="notes.txt")
    store.add_attachment(project["id"], second, filename="notes.txt", replace=True)
    target = tmp_path / "veio-data" / "projects" / project["id"] / "attachments" / "notes.txt"
    assert target.read_text(encoding="utf-8") == "second"


def test_attachment_path_and_filename_traversal_rejected(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("Safe Files")
    source = tmp_path / "safe.txt"
    source.write_text("ok", encoding="utf-8")
    with pytest.raises(ProjectWorkspaceError):
        store.add_attachment(project["id"], source, filename="../escape.txt")
    with pytest.raises(ProjectWorkspaceError):
        store.add_attachment(project["id"], source, filename="nested/file.txt")
    with pytest.raises(ProjectWorkspaceError):
        store.get_project("../other")


def test_remove_attachment_removes_file_and_metadata(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("Remove")
    source = tmp_path / "remove.txt"
    source.write_text("remove", encoding="utf-8")
    store.add_attachment(project["id"], source)
    store.remove_attachment(project["id"], "remove.txt")
    assert store.get_project(project["id"])["attachments"] == []
    assert not (
        tmp_path / "veio-data" / "projects" / project["id"] / "attachments" / "remove.txt"
    ).exists()


def test_permanent_delete_requires_confirmation(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("Delete")
    with pytest.raises(ProjectWorkspaceError):
        store.delete_project(project["id"])
    assert store.delete_project(project["id"], confirm=True) is True
    assert store.list_projects(include_archived=True) == []


def test_symlink_workspace_root_is_rejected(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "workspace-link"
    try:
        link.symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    with pytest.raises(ProjectWorkspaceError):
        ProjectWorkspaceStore(link)


def test_symlink_projects_directory_is_rejected(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    root = tmp_path / "root"
    root.mkdir()
    try:
        (root / "projects").symlink_to(target, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    with pytest.raises(ProjectWorkspaceError):
        ProjectWorkspaceStore(root)


def test_symlink_source_attachment_is_rejected(tmp_path):
    store = make_store(tmp_path)
    project = store.create_project("No Symlinks")
    source = tmp_path / "real.txt"
    source.write_text("real", encoding="utf-8")
    alias = tmp_path / "alias.txt"
    try:
        alias.symlink_to(source)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is unavailable on this platform")
    with pytest.raises(ProjectWorkspaceError):
        store.add_attachment(project["id"], alias)


def test_duplicate_project_id_is_rejected(tmp_path):
    store = make_store(tmp_path)
    store.create_project("First", project_id="same-id")
    with pytest.raises(ProjectWorkspaceError):
        store.create_project("Second", project_id="same-id")


def test_reparse_workspace_root_is_rejected(tmp_path, monkeypatch):
    root = tmp_path / "redirected-workspace"
    monkeypatch.setattr(
        project_workspace_module,
        "has_reparse_component",
        lambda candidate: Path(candidate) == root,
    )
    with pytest.raises(ProjectWorkspaceError, match="redirected"):
        ProjectWorkspaceStore(root)


def test_reparse_project_directory_is_rejected(tmp_path, monkeypatch):
    store = make_store(tmp_path)
    project = store.create_project("Redirected project")
    project_dir = store.projects_root / project["id"]
    monkeypatch.setattr(
        project_workspace_module,
        "has_reparse_component",
        lambda candidate: Path(candidate) == project_dir,
    )
    with pytest.raises(ProjectWorkspaceError, match="redirected"):
        store.get_project(project["id"])


def test_project_metadata_read_is_bounded_after_stat_check(tmp_path, monkeypatch):
    import io
    import modules.core.features.veio_project_workspace as project_module

    store = make_store(tmp_path)
    project = store.create_project("Bounded metadata")
    metadata = store.projects_root / project["id"] / "project.json"
    original_open = Path.open

    def oversized_open(path, mode="r", *args, **kwargs):
        if Path(path) == metadata and mode == "rb":
            return io.BytesIO(b" " * (project_module.MAX_METADATA_BYTES + 1))
        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", oversized_open)
    with pytest.raises(ProjectWorkspaceError, match="size limit"):
        store.get_project(project["id"])
