# -*- coding: utf-8 -*-
"""المرحلة 9 — سجل إصدارات النواتج، مقارنة الإصدارات، والمعاينة المعزولة."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from loky_agent_loop import ToolAgent, central_permission_description
from modules.core.features.veio_artifact_workspace import (
    MAX_DIFF_LINES,
    ArtifactWorkspaceError,
    ArtifactWorkspaceStore,
)
from modules.foundation.permissions import PermissionManager
from modules.integration.gates import ExecutionGate
from modules.services.workspace_agent_tools import build_workspace_tools
from modules.ui.artifact_preview import build_isolated_html

from loky_agent_loop import Tool as ToolAgentTool


def make_agent(tmp_path: Path):
    root = tmp_path / "veio-data"
    artifacts = ArtifactWorkspaceStore(root)
    permissions = PermissionManager()
    gate = ExecutionGate(permissions)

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
        ToolAgentTool, None, artifacts, gate,
        central_permission_description, lambda: {"id": "chat-current"},
        lambda path, label: f"LOCAL_LINK[{label}]::{Path(path).name}",
        lambda: [],
    )
    agent = ToolAgent(
        llm=lambda messages, **kwargs: "{}",
        tools=tools,
        confirm=lambda prompt: True,
        level="auto",
        grant_permission=grant,
    )
    return agent, tools, artifacts


def test_list_versions_returns_metadata_without_content(tmp_path):
    store = ArtifactWorkspaceStore(tmp_path / "data")
    artifact = store.create_artifact("Report", "markdown", "first draft")
    store.update_artifact(artifact["id"], "second draft", expected_version=1, note="typo fixes")

    rows = store.list_versions(artifact["id"])
    assert [row["version"] for row in rows] == [1, 2]
    assert rows[1]["note"] == "typo fixes"
    assert all("content" not in row for row in rows)
    assert all(len(row["sha256"]) == 64 for row in rows)


def test_diff_versions_reports_line_changes(tmp_path):
    store = ArtifactWorkspaceStore(tmp_path / "data")
    artifact = store.create_artifact("Plan", "text", "alpha\nbeta\ngamma\n")
    store.update_artifact(artifact["id"], "alpha\nbeta v2\ngamma\n", expected_version=1)

    result = store.diff_versions(artifact["id"], 1, 2)
    assert result["truncated"] is False
    assert result["diff"].startswith("---")
    assert "-beta\n" in result["diff"]
    assert "+beta v2\n" in result["diff"]


def test_diff_versions_is_bounded_and_validated(tmp_path):
    store = ArtifactWorkspaceStore(tmp_path / "data")
    artifact = store.create_artifact("Big", "text", "line\n" * 4500)
    store.update_artifact(artifact["id"], "changed\n" * 4500, expected_version=1)

    result = store.diff_versions(artifact["id"], 1, 2)
    assert result["truncated"] is True
    assert len(result["diff"].splitlines()) <= MAX_DIFF_LINES

    with pytest.raises(ArtifactWorkspaceError):
        store.diff_versions(artifact["id"], 2, 2)
    with pytest.raises(ArtifactWorkspaceError):
        store.diff_versions(artifact["id"], 1, 99)


def test_isolated_html_svg_is_wrapped_as_inert_image():
    document = build_isolated_html("svg", "<svg><script>alert(1)</script></svg>")
    assert document.startswith("<!doctype html>")
    assert "data:image/svg+xml;base64," in document
    # base64 can never contain angle brackets, so no raw SVG markup remains.
    assert "<svg" not in document


def test_isolated_html_is_sandboxed_iframe_with_escaped_source():
    content = "<html><body><script>alert(1)</script><a href='https://example.com'>x</a></body></html>"
    document = build_isolated_html("html", content)
    assert "<iframe sandbox" in document
    assert "srcdoc=" in document
    assert "&lt;script&gt;" in document
    assert "<script>alert(1)</script>" not in document


def test_text_kinds_are_escaped_and_invalid_input_is_rejected():
    document = build_isolated_html("code", "<img src=x onerror=alert(1)>")
    assert "&lt;img" in document
    assert "<img" not in document

    with pytest.raises(ValueError):
        build_isolated_html("flash", "x")
    with pytest.raises(ValueError):
        build_isolated_html("text", "bad\x00content")
    with pytest.raises(ValueError):
        build_isolated_html("text", "x" * (2 * 1024 * 1024 + 1))


def test_agent_can_list_versions_and_diff_artifacts(tmp_path):
    agent, _tools, artifacts = make_agent(tmp_path)
    created = artifacts.create_artifact("Notes", "markdown", "# v1\nhello\n")
    artifacts.update_artifact(created["id"], "# v2\nworld\n", expected_version=1, note="edit")

    output, ok = agent._call_tool(
        "list_workspace_artifact_versions", {"artifact_id": created["id"]})
    assert ok
    listing = json.loads(output)
    assert listing["count"] == 2
    assert listing["versions"][1]["note"] == "edit"

    output, ok = agent._call_tool(
        "diff_workspace_artifact_versions",
        {"artifact_id": created["id"], "from_version": 1, "to_version": 2})
    assert ok
    diff_result = json.loads(output)
    assert diff_result["from_version"] == 1
    assert diff_result["to_version"] == 2
    assert "+world" in diff_result["diff"]

    output, ok = agent._call_tool(
        "diff_workspace_artifact_versions",
        {"artifact_id": created["id"], "from_version": 1, "to_version": 1})
    assert not ok


def test_new_tools_are_registered_with_read_confirmations(tmp_path):
    agent, tools, _artifacts = make_agent(tmp_path)
    by_name = {tool.name: tool for tool in tools}
    for name in ("list_workspace_artifact_versions",
                 "diff_workspace_artifact_versions",
                 "open_workspace_artifact_preview"):
        assert name in by_name
        tool = by_name[name]
        assert getattr(tool, "permission", None) == "privacy_read"
        assert getattr(tool, "always_confirm", None) is True


def test_open_artifact_preview_is_graceful_without_app():
    import modules.ui.artifact_preview as preview
    if preview.QT_AVAILABLE:
        from PySide6.QtWidgets import QApplication
        if QApplication.instance() is not None:
            pytest.skip("an application instance already exists in this session")
    message = preview.open_artifact_preview(None, None)
    assert isinstance(message, str) and message
