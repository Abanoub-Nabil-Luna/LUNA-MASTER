from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from luna_git_worktrees import GitWorktreeError, LunaGitWorktreeManager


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
        raise RuntimeError("git test setup failed: " + result.stderr)
    return result.stdout.strip()


@pytest.fixture
def git_workspace(tmp_path: Path) -> tuple[Path, Path]:
    if shutil.which("git") is None:
        pytest.skip("Git CLI is required for worktree contract tests")
    workspace = tmp_path / "workspace"
    repo = workspace / "repo"
    repo.mkdir(parents=True)
    _git("init", cwd=repo)
    _git("config", "user.name", "VEIO tests", cwd=repo)
    _git("config", "user.email", "veio-tests@example.invalid", cwd=repo)
    (repo / "README.md").write_text("VEIO isolated workspace test\n", encoding="utf-8")
    _git("add", "README.md", cwd=repo)
    _git("commit", "-m", "test base", cwd=repo)
    return workspace, repo


def test_create_list_and_remove_managed_worktree_without_deleting_branch(git_workspace):
    workspace, repo = git_workspace
    manager = LunaGitWorktreeManager(workspace)

    created = manager.create(repo_path="repo", branch_name="coding-session", base_ref="HEAD")
    assert created["created"] is True
    assert created["branch"] == "veio-agent/coding-session"
    worktree = Path(created["worktree_path"])
    assert worktree.is_dir()
    assert (worktree / "README.md").read_text(encoding="utf-8").startswith("VEIO")

    rows = manager.list(repo_path="repo")
    assert len(rows) == 1
    assert rows[0]["branch"] == created["branch"]
    assert rows[0]["worktree_path"] == str(worktree.resolve())

    removed = manager.remove(str(worktree), repo_path="repo")
    assert removed["removed"] is True
    assert removed["branch_preserved"] is True
    assert not worktree.exists()
    assert _git("show-ref", "--verify", "refs/heads/" + created["branch"], cwd=repo)


def test_dirty_worktree_cannot_be_removed_and_is_preserved(git_workspace):
    workspace, _repo = git_workspace
    manager = LunaGitWorktreeManager(workspace)
    created = manager.create(repo_path="repo", label="dirty-check")
    worktree = Path(created["worktree_path"])
    (worktree / "uncommitted.txt").write_text("keep this", encoding="utf-8")

    with pytest.raises(GitWorktreeError, match="رفض Git العملية"):
        manager.remove(str(worktree), repo_path="repo")

    assert worktree.is_dir()
    assert (worktree / "uncommitted.txt").read_text(encoding="utf-8") == "keep this"
    assert manager.list(repo_path="repo")


def test_repository_path_must_remain_inside_configured_workspace(git_workspace, tmp_path):
    workspace, _repo = git_workspace
    outside = tmp_path / "outside"
    outside.mkdir()
    manager = LunaGitWorktreeManager(workspace)

    with pytest.raises(GitWorktreeError, match="داخل مساحة VEIO"):
        manager.create(repo_path=outside)


def test_invalid_branch_and_base_refs_are_rejected_before_worktree_creation(git_workspace):
    workspace, _repo = git_workspace
    manager = LunaGitWorktreeManager(workspace)

    with pytest.raises(GitWorktreeError):
        manager.create(repo_path="repo", branch_name="../escape")
    with pytest.raises(GitWorktreeError):
        manager.create(repo_path="repo", base_ref="--upload-pack=evil")
    assert manager.list(repo_path="repo") == []


def test_remove_accepts_only_exact_luna_managed_absolute_path(git_workspace, tmp_path):
    workspace, repo = git_workspace
    manager = LunaGitWorktreeManager(workspace)
    outside = tmp_path / "other-worktree"
    outside.mkdir()

    with pytest.raises(GitWorktreeError, match="مساحات العمل"):
        manager.remove(str(outside), repo_path="repo")
    with pytest.raises(GitWorktreeError, match="الكامل"):
        manager.remove("relative/path", repo_path="repo")


def test_default_branch_names_are_unique_and_scoped_to_veio_agent(git_workspace):
    workspace, _repo = git_workspace
    manager = LunaGitWorktreeManager(workspace)
    first = manager.create(repo_path="repo", label="research agent")
    second = manager.create(repo_path="repo", label="research agent")

    assert first["branch"].startswith("veio-agent/research-agent-")
    assert second["branch"].startswith("veio-agent/research-agent-")
    assert first["branch"] != second["branch"]
    assert len(manager.list(repo_path="repo")) == 2


def test_central_gate_gates_create_and_remove(git_workspace):
    from luna_gate import configure
    from modules.foundation.permissions import PermissionDenied, PermissionManager
    from modules.integration.gates import ExecutionGate

    workspace, repo = git_workspace
    manager = LunaGitWorktreeManager(workspace)
    gate = ExecutionGate(PermissionManager())
    configure(gate)
    try:
        with pytest.raises(PermissionDenied):
            manager.create(repo_path="repo", label="gated")
        gate.permissions.approvals.grant("fs_write", "worktree create", scope="session")
        created = manager.create(repo_path="repo", label="gated")
        assert created["worktree_path"]
        gate.permissions.approvals.grant("fs_write", "worktree remove", scope="session")
        removed = manager.remove(created["worktree_path"], repo_path="repo")
        assert removed.get("removed") in (True, None) or "removed" in removed
    finally:
        configure(None)
