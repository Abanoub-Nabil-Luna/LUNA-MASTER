from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from luna_capability_runtime import CapabilityRuntime


def _git(*args: str, cwd: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(cwd), *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=10,
    )
    if result.returncode:
        raise RuntimeError("git test setup failed")
    return result.stdout.strip()


def _git_repo(tmp_path: Path) -> Path:
    if shutil.which("git") is None:
        pytest.skip("Git CLI is required for runtime worktree tests")
    repo = tmp_path / "veio-project"
    repo.mkdir()
    _git("init", cwd=repo)
    _git("config", "user.name", "VEIO tests", cwd=repo)
    _git("config", "user.email", "veio-tests@example.invalid", cwd=repo)
    (repo / "README.md").write_text("VEIO runtime test\n", encoding="utf-8")
    _git("add", "README.md", cwd=repo)
    _git("commit", "-m", "test base", cwd=repo)
    return repo


def test_capability_runtime_registers_approved_git_worktree_tools(tmp_path):
    repo = _git_repo(tmp_path)
    runtime = CapabilityRuntime(project_root=repo)
    specs = {item["name"]: item for item in runtime.tool_specs()}

    expected = {
        "create_agent_worktree",
        "list_agent_worktrees",
        "remove_agent_worktree",
    }
    assert expected <= set(specs)
    assert specs["create_agent_worktree"]["risk"] == "write"
    assert specs["create_agent_worktree"]["always_confirm"] is True
    assert specs["create_agent_worktree"]["permission"] == "fs_write"
    assert specs["create_agent_worktree"]["local_only"] is True
    assert specs["list_agent_worktrees"]["risk"] == "read"
    assert specs["list_agent_worktrees"]["always_confirm"] is False
    assert specs["remove_agent_worktree"]["always_confirm"] is True
    assert specs["remove_agent_worktree"]["permission"] == "fs_write"

    created = json.loads(specs["create_agent_worktree"]["fn"]({
        "branch_name": "runtime-check",
        "base_ref": "HEAD",
    }))
    assert created["created"] is True
    assert created["branch"] == "veio-agent/runtime-check"
    assert created["execution_started"] is False

    listed = json.loads(specs["list_agent_worktrees"]["fn"]({}))
    assert listed["count"] == 1
    assert listed["worktrees"][0]["branch"] == created["branch"]

    removed = json.loads(specs["remove_agent_worktree"]["fn"]({
        "worktree_path": created["worktree_path"],
    }))
    assert removed["removed"] is True
    assert removed["branch_preserved"] is True
    assert Path(created["worktree_path"]).exists() is False


def test_capability_snapshot_reports_git_worktree_setup(tmp_path):
    repo = _git_repo(tmp_path)
    runtime = CapabilityRuntime(project_root=repo)
    row = {item["key"]: item for item in runtime.snapshot()}["git_worktrees"]
    assert row["state"] == "configured"
    assert "modules/core/luna_git_worktrees.py" in row["runtime"]
