# -*- coding: utf-8 -*-
"""Integration tests for the project/artifact tools exposed to the chat agent."""
from __future__ import annotations

from pathlib import Path

from loky_agent_loop import ToolAgent, central_permission_description
from modules.core.features.veio_artifact_workspace import ArtifactWorkspaceStore
from modules.core.features.veio_project_workspace import ProjectWorkspaceStore
from modules.foundation.permissions import PermissionManager
from modules.integration.gates import ExecutionGate
from modules.services.workspace_agent_tools import build_workspace_tools
import modules.services.workspace_agent_tools as workspace_agent_tools_module


def make_agent(tmp_path: Path):
    root = tmp_path / "veio-data"
    projects = ProjectWorkspaceStore(root)
    artifacts = ArtifactWorkspaceStore(root, project_store=projects)
    permissions = PermissionManager()
    gate = ExecutionGate(permissions)
    allowed_root = tmp_path / "Desktop"
    allowed_root.mkdir()

    def grant(permission: str, description: str) -> bool:
        permissions.approvals.grant(
            permission,
            description,
            scope="once",
            ttl_minutes=2,
            bind_description=True,
        )
        return True

    tools = build_workspace_tools(
        ToolAgentTool,
        projects,
        artifacts,
        gate,
        central_permission_description,
        lambda: {"id": "chat-current"},
        lambda path, label: f"LOCAL_LINK[{label}]::{Path(path).name}",
        lambda: [allowed_root],
    )
    agent = ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=tools,
        confirm=lambda prompt: True,
        level="auto",
        grant_permission=grant,
    )
    return agent, projects, artifacts, allowed_root


# Import the exact legacy Tool contract after the helper's imports stay lightweight.
from loky_agent_loop import Tool as ToolAgentTool


def test_agent_can_create_list_and_link_a_project(tmp_path):
    agent, projects, _artifacts, _allowed_root = make_agent(tmp_path)

    output, ok = agent._call_tool(
        "create_project_workspace",
        {
            "name": "VEIO Research",
            "description": "Assistant feature research",
            "instructions": "Keep this project's research separate.",
            "tags": ["research", "veio"],
        },
    )
    assert ok
    import json
    created = json.loads(output)
    project_id = created["project"]["id"]
    assert created["current_chat_linked"] is True
    assert projects.get_project(project_id)["conversation_ids"] == ["chat-current"]

    output, ok = agent._call_tool("list_project_workspaces", {})
    assert ok
    listing = json.loads(output)
    assert listing["count"] == 1
    assert listing["projects"][0]["id"] == project_id


def test_agent_can_update_project_and_save_reference(tmp_path):
    agent, projects, _artifacts, _allowed_root = make_agent(tmp_path)
    project = projects.create_project("Initial")

    output, ok = agent._call_tool(
        "update_project_workspace",
        {
            "project_id": project["id"],
            "name": "Updated",
            "status": "paused",
            "tags": "one,two",
        },
    )
    assert ok
    import json
    updated = json.loads(output)["project"]
    assert updated["name"] == "Updated"
    assert updated["status"] == "paused"
    assert updated["tags"] == ["one", "two"]

    output, ok = agent._call_tool(
        "add_project_reference",
        {"project_id": project["id"], "url": "https://example.com/research", "label": "Source"},
    )
    assert ok
    assert projects.get_project(project["id"])["links"][0]["url"] == "https://example.com/research"


def test_agent_attachment_copy_is_scoped_and_text_read_requires_approval(tmp_path):
    agent, projects, _artifacts, allowed_root = make_agent(tmp_path)
    project = projects.create_project("Files")
    source = allowed_root / "notes.md"
    source.write_text("# Local notes\nOnly this project's data.", encoding="utf-8")

    output, ok = agent._call_tool(
        "add_project_attachment",
        {"project_id": project["id"], "file_path": str(source)},
    )
    assert ok
    assert projects.get_project(project["id"])["attachments"][0]["filename"] == "notes.md"

    output, ok = agent._call_tool(
        "read_project_attachment",
        {"project_id": project["id"], "filename": "notes.md"},
    )
    assert ok
    assert "Only this project's data." in output


def test_agent_rejects_attachment_outside_approved_user_roots(tmp_path):
    agent, projects, _artifacts, _allowed_root = make_agent(tmp_path)
    project = projects.create_project("Files")
    outside = tmp_path / "outside.txt"
    outside.write_text("not allowed", encoding="utf-8")

    output, ok = agent._call_tool(
        "add_project_attachment",
        {"project_id": project["id"], "file_path": str(outside)},
    )
    assert not ok
    assert "outside VEIO's approved user folders" in output
    assert projects.get_project(project["id"])["attachments"] == []


def test_agent_rejects_environment_files_and_application_state_directories(tmp_path):
    agent, projects, _artifacts, allowed_root = make_agent(tmp_path)
    project = projects.create_project("Protected inputs")
    env_file = allowed_root / ".env.local"
    env_file.write_text("TOKEN=not-for-import", encoding="utf-8")
    protected_dir = allowed_root / ".git"
    protected_dir.mkdir()
    git_config = protected_dir / "config"
    git_config.write_text("[core]\n", encoding="utf-8")

    for source in (env_file, git_config):
        output, ok = agent._call_tool(
            "add_project_attachment",
            {"project_id": project["id"], "file_path": str(source)},
        )
        assert not ok
    assert projects.get_project(project["id"])["attachments"] == []


def test_agent_rejects_symlinked_parent_folder(tmp_path):
    import pytest

    agent, projects, _artifacts, allowed_root = make_agent(tmp_path)
    project = projects.create_project("No symlink parents")
    real_dir = allowed_root / "real"
    real_dir.mkdir()
    source = real_dir / "notes.txt"
    source.write_text("safe", encoding="utf-8")
    alias = allowed_root / "alias"
    try:
        alias.symlink_to(real_dir, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("directory symlink creation is unavailable on this platform")

    output, ok = agent._call_tool(
        "add_project_attachment",
        {"project_id": project["id"], "file_path": str(alias / "notes.txt")},
    )
    assert not ok
    assert projects.get_project(project["id"])["attachments"] == []


def test_agent_can_create_read_update_and_restore_artifacts(tmp_path):
    agent, projects, artifacts, _allowed_root = make_agent(tmp_path)
    project = projects.create_project("Research")

    output, ok = agent._call_tool(
        "create_workspace_artifact",
        {
            "title": "Research notes",
            "kind": "markdown",
            "content": "# First draft\nInitial findings.",
            "project_id": project["id"],
        },
    )
    assert ok
    import json
    created = json.loads(output)
    artifact_id = created["artifact"]["id"]
    assert created["artifact"]["current_version"] == 1
    assert created["open_link"].startswith("LOCAL_LINK[")

    output, ok = agent._call_tool(
        "update_workspace_artifact",
        {"artifact_id": artifact_id, "expected_version": 1, "content": "# Second draft"},
    )
    assert ok
    updated = json.loads(output)["artifact"]
    assert updated["current_version"] == 2

    output, ok = agent._call_tool(
        "get_workspace_artifact",
        {"artifact_id": artifact_id, "version": 1},
    )
    assert ok
    assert "Initial findings." in json.loads(output)["content"]

    output, ok = agent._call_tool(
        "restore_workspace_artifact",
        {"artifact_id": artifact_id, "version": 1, "expected_version": 2},
    )
    assert ok
    assert json.loads(output)["artifact"]["current_version"] == 3
    assert artifacts.get_artifact(artifact_id)["content"] == "# First draft\nInitial findings."


def test_agent_cannot_overwrite_artifact_from_stale_version(tmp_path):
    agent, _projects, artifacts, _allowed_root = make_agent(tmp_path)
    artifact = artifacts.create_artifact("Draft", "markdown", "v1")
    artifacts.update_artifact(artifact["id"], "v2", expected_version=1)

    output, ok = agent._call_tool(
        "update_workspace_artifact",
        {"artifact_id": artifact["id"], "expected_version": 1, "content": "stale"},
    )
    assert not ok
    assert artifacts.get_artifact(artifact["id"])["content"] == "v2"


def test_workspace_artifact_tool_accepts_boolean_strings_without_inverting_state(tmp_path):
    agent, _projects, artifacts, _allowed_root = make_agent(tmp_path)
    artifact = artifacts.create_artifact("Boolean archive", "text", "content")

    output, ok = agent._call_tool(
        "archive_workspace_artifact",
        {"artifact_id": artifact["id"], "archived": "true"},
    )
    assert ok
    assert artifacts.list_artifacts() == []

    output, ok = agent._call_tool(
        "list_workspace_artifacts",
        {"include_archived": "true"},
    )
    assert ok
    import json
    assert json.loads(output)["count"] == 1

    output, ok = agent._call_tool(
        "archive_workspace_artifact",
        {"artifact_id": artifact["id"], "archived": "false"},
    )
    assert ok
    assert len(artifacts.list_artifacts()) == 1


def test_workspace_tools_fail_closed_when_stores_are_unavailable(tmp_path):
    tools = build_workspace_tools(
        ToolAgentTool, None, None, object(), central_permission_description,
        lambda: {"id": "chat"}, lambda path, label: "", lambda: [],
    )
    assert tools == []



def test_agent_rejects_windows_reparse_source_before_resolving(tmp_path, monkeypatch):
    agent, projects, _artifacts, allowed_root = make_agent(tmp_path)
    project = projects.create_project("No reparse source")
    source = allowed_root / "notes.txt"
    source.write_text("private", encoding="utf-8")
    original_guard = workspace_agent_tools_module.has_reparse_component

    def guard(candidate):
        if Path(candidate) == source:
            return True
        return original_guard(candidate)

    monkeypatch.setattr(workspace_agent_tools_module, "has_reparse_component", guard)
    output, ok = agent._call_tool(
        "add_project_attachment",
        {"project_id": project["id"], "file_path": str(source)},
    )
    assert not ok
    assert projects.get_project(project["id"])["attachments"] == []


def test_agent_read_refuses_reparse_attachment_even_when_metadata_is_valid(tmp_path, monkeypatch):
    agent, projects, _artifacts, allowed_root = make_agent(tmp_path)
    project = projects.create_project("No reparse read")
    source = allowed_root / "notes.txt"
    source.write_text("must not be read", encoding="utf-8")
    projects.add_attachment(project["id"], source)
    stored = projects.attachment_directory(project["id"]) / "notes.txt"
    original_guard = workspace_agent_tools_module.has_reparse_component

    def guard(candidate):
        if Path(candidate) == stored:
            return True
        return original_guard(candidate)

    monkeypatch.setattr(workspace_agent_tools_module, "has_reparse_component", guard)
    output, ok = agent._call_tool(
        "read_project_attachment",
        {"project_id": project["id"], "filename": "notes.txt"},
    )
    assert not ok
    assert "unsafe" in output.lower() or "reparse" in output.lower()


def test_artifact_open_link_is_suppressed_for_reparse_version_path(tmp_path, monkeypatch):
    agent, _projects, artifacts, _allowed_root = make_agent(tmp_path)
    original_guard = workspace_agent_tools_module.has_reparse_component
    target = artifacts.artifacts_root / "artifact-placeholder" / "versions"

    def guard(candidate):
        path = Path(candidate)
        if path.name == "v000001.txt" or path == target:
            return True
        return original_guard(candidate)

    monkeypatch.setattr(workspace_agent_tools_module, "has_reparse_component", guard)
    output, ok = agent._call_tool(
        "create_workspace_artifact",
        {"title": "Safe link", "kind": "text", "content": "local only"},
    )
    assert ok
    import json
    result = json.loads(output)
    assert result["open_link"] == ""
