"""Safe, owner-scoped Git worktrees for isolated VEIO coding sessions.

This is a small VEIO-owned adapter around Git's native worktree feature. It
implements the isolated-workspace pattern popularized by agentic IDEs without
importing a proprietary IDE runtime or executing any model-generated commands.

Guardrails:
- repositories must be inside the configured VEIO workspace root;
- worktrees are created beside the repository in a dedicated managed directory;
- only generated/validated `veio-agent/*` branches are created;
- base refs are resolved to commit SHAs before use;
- no shell is used, commands have a timeout, and output is not echoed;
- removal never uses --force and Git refuses worktrees with local changes;
- branch deletion, merging, pushes, and code execution are deliberately absent.
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import luna_gate  # الحد المركزي للصلاحيات — بدون بوابة/موافقة = رفض


class GitWorktreeError(ValueError):
    """A Git worktree request is invalid, unavailable, or unsafe."""


_BRANCH_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,119}$")
_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,119}$")
_LABEL_RE = re.compile(r"[^A-Za-z0-9_-]+")


def _within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def _safe_branch(value: str) -> str:
    branch = str(value or "").strip()
    if not branch.startswith("veio-agent/"):
        branch = "veio-agent/" + branch
    if not _BRANCH_RE.fullmatch(branch):
        raise GitWorktreeError("اسم الفرع غير صالح.")
    if (
        ".." in branch
        or "//" in branch
        or "@{" in branch
        or branch.endswith("/")
        or branch.endswith(".")
        or any(part.startswith(".") or part.endswith(".lock") for part in branch.split("/"))
    ):
        raise GitWorktreeError("اسم الفرع يحتوي على جزء غير مسموح.")
    return branch


def _safe_ref(value: str) -> str:
    ref = str(value or "HEAD").strip() or "HEAD"
    if not _REF_RE.fullmatch(ref) or ref.startswith("-"):
        raise GitWorktreeError("مرجع Git الأساسي غير صالح.")
    if (
        ".." in ref
        or "//" in ref
        or "@{" in ref
        or ref.endswith("/")
        or ref.endswith(".")
        or any(part.startswith(".") or part.endswith(".lock") for part in ref.split("/"))
    ):
        raise GitWorktreeError("مرجع Git الأساسي يحتوي على جزء غير مسموح.")
    return ref


class LunaGitWorktreeManager:
    """Create/list/remove isolated worktrees for repositories inside one workspace."""

    def __init__(
        self,
        workspace_root: str | Path,
        *,
        git_executable: str | None = None,
        timeout_seconds: float = 20.0,
    ) -> None:
        self.workspace_root = Path(workspace_root).expanduser().resolve()
        self.git_executable = git_executable or shutil.which("git")
        self.timeout_seconds = max(3.0, min(float(timeout_seconds), 60.0))

    @property
    def available(self) -> bool:
        return bool(self.git_executable)

    def status(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "engine": "git worktree",
            "workspace_root": str(self.workspace_root),
            "managed_directory_pattern": "../.<repository>-veio-worktrees/",
            "execution_enabled": False,
            "force_remove_enabled": False,
        }

    def _run(self, cwd: Path, *args: str, allow_failure: bool = False) -> str:
        if not self.git_executable:
            raise GitWorktreeError("Git غير مثبت أو غير موجود في PATH.")
        command = [self.git_executable, "-C", str(cwd), *[str(item) for item in args]]
        kwargs: dict[str, Any] = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "timeout": self.timeout_seconds,
            "check": False,
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            result = subprocess.run(command, **kwargs)
        except subprocess.TimeoutExpired:
            raise GitWorktreeError("انتهت مهلة أمر Git؛ لم تُستخدم أي عملية إجبارية.") from None
        except OSError:
            raise GitWorktreeError("تعذر تشغيل Git على هذا الجهاز.") from None
        if result.returncode != 0 and not allow_failure:
            raise GitWorktreeError(
                "رفض Git العملية (exit %d). افحص حالة المستودع؛ لم تُستخدم --force."
                % result.returncode
            )
        return str(result.stdout or "")

    def _safe_candidate(self, raw_path: str | Path | None) -> Path:
        candidate = Path(raw_path).expanduser() if raw_path else self.workspace_root
        if not candidate.is_absolute():
            candidate = self.workspace_root / candidate
        candidate = Path(os.path.abspath(str(candidate)))
        if not _within(candidate, self.workspace_root):
            raise GitWorktreeError("مسار المستودع يجب أن يكون داخل مساحة VEIO المسموحة.")
        current = candidate
        while _within(current, self.workspace_root):
            if current.is_symlink():
                raise GitWorktreeError("لا يُسمح بمسارات رمزية داخل مساحة العمل.")
            if current == self.workspace_root:
                break
            current = current.parent
        try:
            resolved = candidate.resolve(strict=True)
        except OSError:
            raise GitWorktreeError("مجلد المستودع غير موجود.") from None
        if not _within(resolved, self.workspace_root) or not resolved.is_dir():
            raise GitWorktreeError("مجلد المستودع خارج مساحة VEIO أو غير صالح.")
        return resolved

    def _repo(self, raw_path: str | Path | None) -> Path:
        candidate = self._safe_candidate(raw_path)
        top = self._run(candidate, "rev-parse", "--show-toplevel").strip()
        try:
            root = Path(top).resolve(strict=True)
        except OSError:
            raise GitWorktreeError("تعذر تحديد جذر مستودع Git.") from None
        if not _within(root, self.workspace_root) or not root.is_dir() or root.is_symlink():
            raise GitWorktreeError("جذر Git خارج مساحة VEIO المسموحة.")
        bare = self._run(root, "rev-parse", "--is-bare-repository").strip().lower()
        if bare == "true":
            raise GitWorktreeError("لا يمكن إنشاء مساحة عمل من مستودع bare.")
        return root

    def _managed_root(self, repo_root: Path) -> Path:
        managed = repo_root.parent / ("." + repo_root.name + "-veio-worktrees")
        if managed.is_symlink():
            raise GitWorktreeError("مجلد مساحات العمل المُدارة رابط رمزي غير مسموح.")
        if managed.exists() and not managed.is_dir():
            raise GitWorktreeError("مسار مساحات العمل المُدارة ليس مجلداً.")
        return managed

    def _base_commit(self, repo_root: Path, base_ref: str) -> str:
        ref = _safe_ref(base_ref)
        output = self._run(repo_root, "rev-parse", "--verify", ref + "^{commit}")
        commit = output.strip().splitlines()[0] if output.strip() else ""
        if not re.fullmatch(r"[0-9a-fA-F]{40,64}", commit):
            raise GitWorktreeError("لم يُرجع Git معرّف commit صالحاً.")
        return commit

    def create(
        self,
        *,
        repo_path: str | Path | None = None,
        branch_name: str = "",
        base_ref: str = "HEAD",
        label: str = "agent",
    ) -> dict[str, Any]:
        luna_gate.require(
            'fs_write',
            'إنشاء مساحة عمل Git معزولة (فرع veio-agent/* داخل مجلد مُدار)',
            origin='user')
        repo_root = self._repo(repo_path)
        if branch_name:
            branch = _safe_branch(branch_name)
        else:
            safe_label = _LABEL_RE.sub("-", str(label or "agent")).strip("-_")[:24] or "agent"
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            branch = _safe_branch(
                "veio-agent/%s-%s-%s" % (safe_label, stamp, secrets.token_hex(3))
            )
        checked = self._run(repo_root, "check-ref-format", "--branch", branch, allow_failure=True)
        # --branch prints the branch name on success; a non-zero exit is rejected.
        if checked.strip() != branch:
            raise GitWorktreeError("اسم الفرع لا يجتاز تحقق Git.")
        base_commit = self._base_commit(repo_root, base_ref)
        managed_root = self._managed_root(repo_root)
        managed_root.mkdir(parents=True, exist_ok=True)
        if managed_root.is_symlink():
            raise GitWorktreeError("مجلد مساحات العمل المُدارة لا يمكن أن يكون رابطاً رمزياً.")
        folder = _LABEL_RE.sub("-", branch.replace("/", "-")).strip("-_")[:72] or "agent"
        target = managed_root / (folder + "-" + secrets.token_hex(4))
        if target.exists() or target.is_symlink():
            raise GitWorktreeError("مسار مساحة العمل موجود مسبقاً.")
        self._run(repo_root, "worktree", "add", "-b", branch, str(target), base_commit)
        return {
            "created": True,
            "repository": str(repo_root),
            "branch": branch,
            "base_commit": base_commit,
            "worktree_path": str(target),
            "execution_started": False,
            "note": "مساحة معزولة أُنشئت؛ لم يتم تشغيل كود أو دمج تغييرات أو حذف فرع.",
        }

    def list(self, *, repo_path: str | Path | None = None) -> list[dict[str, Any]]:
        repo_root = self._repo(repo_path)
        managed_root = self._managed_root(repo_root)
        if not managed_root.exists():
            return []
        output = self._run(repo_root, "worktree", "list", "--porcelain")
        entries: list[dict[str, Any]] = []
        for block in re.split(r"\n\s*\n", output.strip()):
            fields: dict[str, str] = {}
            for line in block.splitlines():
                key, _, value = line.partition(" ")
                fields[key] = value
            raw = fields.get("worktree", "")
            if not raw:
                continue
            try:
                path = Path(raw).resolve(strict=True)
            except OSError:
                continue
            if not _within(path, managed_root.resolve()):
                continue
            entries.append({
                "worktree_path": str(path),
                "branch": fields.get("branch", "").removeprefix("refs/heads/"),
                "commit": fields.get("HEAD", ""),
                "detached": "detached" in fields,
                "locked": "locked" in fields,
            })
        return entries

    def remove(
        self,
        worktree_path: str | Path,
        *,
        repo_path: str | Path | None = None,
    ) -> dict[str, Any]:
        luna_gate.require(
            'fs_write',
            'إزالة مساحة عمل Git أنشأتها LUNA (بلا --force وبلا حذف فرع)',
            origin='user')
        repo_root = self._repo(repo_path)
        managed_root = self._managed_root(repo_root)
        candidate = Path(worktree_path).expanduser()
        if not candidate.is_absolute():
            raise GitWorktreeError("استخدم مسار مساحة العمل الكامل الذي أعادته LUNA.")
        if candidate.is_symlink():
            raise GitWorktreeError("لا يمكن إزالة مساحة عمل عبر رابط رمزي.")
        try:
            target = candidate.resolve(strict=True)
        except OSError:
            raise GitWorktreeError("مساحة العمل غير موجودة.") from None
        # مجلد المساحات المُدارة قد لا يكون موجودًا بعد (لا توجد مساحات مُنشأة):
        # resolve بلا strict حتى نرفض المسار الخارجي بالرسالة الصحيحة لا «غير موجودة».
        managed = managed_root.resolve()
        if target == repo_root or not _within(target, managed):
            raise GitWorktreeError("يمكن إزالة مساحات العمل التي أنشأتها LUNA فقط.")
        listed = {row["worktree_path"] for row in self.list(repo_path=repo_root)}
        if str(target) not in listed:
            raise GitWorktreeError("مساحة العمل غير مسجلة ضمن مساحات LUNA المُدارة.")
        # Deliberately omit --force: Git must refuse dirty worktrees.
        self._run(repo_root, "worktree", "remove", "--", str(target))
        try:
            managed.rmdir()
        except OSError:
            pass
        return {
            "removed": True,
            "worktree_path": str(target),
            "branch_preserved": True,
            "note": "أُزيل مجلد مساحة العمل النظيفة فقط؛ الفرع لم يُحذف.",
        }


__all__ = ["LunaGitWorktreeManager", "GitWorktreeError"]
