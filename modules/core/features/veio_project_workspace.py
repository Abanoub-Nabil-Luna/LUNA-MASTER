# -*- coding: utf-8 -*-
"""VEIO Project Workspaces — persistent, isolated context for each user project.

This is a VEIO-native adaptation of the Projects/Spaces pattern used by
ChatGPT, Claude, and Perplexity, plus profile/workspace isolation patterns
studied in MIT-licensed Hermes/Holix references.

It intentionally does NOT execute project instructions, skills, scripts, URLs,
or tools. It stores project metadata and user-selected local attachments only.
The caller remains responsible for applying Luna Gate permissions before
reading/importing files or invoking tools.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import tempfile
import threading

from modules.foundation.path_safety import has_reparse_component, path_lock

from modules.core.core_foundation.loky_foundation import managed_remove_file, managed_remove_tree
import time
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

MAX_PROJECTS = 250
MAX_NAME_CHARS = 120
MAX_DESCRIPTION_CHARS = 4_000
MAX_INSTRUCTIONS_CHARS = 20_000
MAX_TAGS = 40
MAX_SKILLS = 60
MAX_CONVERSATIONS = 500
MAX_LINKS = 100
MAX_ATTACHMENTS = 300
MAX_ATTACHMENT_BYTES = 50 * 1024 * 1024
MAX_METADATA_BYTES = 512 * 1024
PROJECT_STATES = {"active", "paused", "archived"}
PROJECT_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}$")


class ProjectWorkspaceError(ValueError):
    """Invalid project workspace request or unsafe storage state."""


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


def _bounded_text(value: Any, limit: int, field: str, *, required: bool = False) -> str:
    text = str(value or "").strip()
    if required and not text:
        raise ProjectWorkspaceError(f"{field} is required")
    if len(text) > limit:
        raise ProjectWorkspaceError(f"{field} exceeds {limit} characters")
    return text


def _safe_project_id(value: Any) -> str:
    project_id = str(value or "").strip()
    if not PROJECT_ID_RE.fullmatch(project_id) or ".." in project_id:
        raise ProjectWorkspaceError("invalid project id")
    return project_id


def _safe_filename(value: Any) -> str:
    filename = str(value or "").strip()
    invalid = set('<>:"|?*\\\\/')
    if (
        filename in {"", ".", ".."}
        or len(filename) > 180
        or any(ord(char) < 32 or char in invalid for char in filename)
    ):
        raise ProjectWorkspaceError("invalid attachment filename")
    return filename


def _safe_link(value: Any) -> str:
    raw = str(value or "").strip()
    if not raw or len(raw) > 2_048:
        raise ProjectWorkspaceError("link is empty or too long")
    try:
        parsed = urlsplit(raw)
    except ValueError as exc:
        raise ProjectWorkspaceError("invalid link") from exc
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        raise ProjectWorkspaceError("only absolute HTTP(S) links are allowed")
    if parsed.username or parsed.password:
        raise ProjectWorkspaceError("links containing credentials are not allowed")
    # Fragments are UI state and are not needed as project references.
    return urlunsplit((parsed.scheme.lower(), parsed.netloc, parsed.path, parsed.query, ""))


class ProjectWorkspaceStore:
    """Local project catalog with isolated directories and atomic JSON metadata.

    Root layout:
        <root>/projects/<project-id>/project.json
        <root>/projects/<project-id>/attachments/

    No project content is executed or transmitted by this class.
    """

    def __init__(self, root: str | Path):
        raw_root = Path(root).expanduser()
        with path_lock(raw_root):
            if has_reparse_component(raw_root):
                raise ProjectWorkspaceError("workspace root contains a redirected path")
            raw_root.mkdir(parents=True, exist_ok=True)
            if has_reparse_component(raw_root):
                raise ProjectWorkspaceError("workspace root changed to a redirected path")
            self.root = raw_root.resolve()
            self.projects_root = self.root / "projects"
            if has_reparse_component(self.projects_root):
                raise ProjectWorkspaceError("projects directory contains a redirected path")
            self.projects_root.mkdir(parents=True, exist_ok=True)
            if has_reparse_component(self.projects_root):
                raise ProjectWorkspaceError("projects directory changed to a redirected path")
            if self.projects_root.resolve().parent != self.root:
                raise ProjectWorkspaceError("projects directory escapes workspace root")
        self._lock = threading.RLock()

    def _project_dir(self, project_id: str, *, must_exist: bool = True) -> Path:
        project_id = _safe_project_id(project_id)
        path = self.projects_root / project_id
        if has_reparse_component(path):
            raise ProjectWorkspaceError("project directory contains a redirected path")
        if must_exist and not path.is_dir():
            raise ProjectWorkspaceError(f"project not found: {project_id}")
        if path.exists() and path.resolve().parent != self.projects_root.resolve():
            raise ProjectWorkspaceError("project directory escapes workspace root")
        return path

    def _metadata_path(self, project_id: str, *, must_exist: bool = True) -> Path:
        directory = self._project_dir(project_id, must_exist=must_exist)
        path = directory / "project.json"
        if has_reparse_component(path):
            raise ProjectWorkspaceError("project metadata contains a redirected path")
        return path

    def _read(self, project_id: str) -> dict:
        path = self._metadata_path(project_id)
        try:
            if has_reparse_component(path):
                raise ProjectWorkspaceError("project metadata path was redirected")
            if path.stat().st_size > MAX_METADATA_BYTES:
                raise ProjectWorkspaceError("project metadata exceeds size limit")
            with path.open("rb") as stream:
                raw = stream.read(MAX_METADATA_BYTES + 1)
            if len(raw) > MAX_METADATA_BYTES:
                raise ProjectWorkspaceError("project metadata exceeds size limit")
            data = json.loads(raw.decode("utf-8"))
            if has_reparse_component(path):
                raise ProjectWorkspaceError("project metadata path changed while reading")
        except ProjectWorkspaceError:
            raise
        except (OSError, ValueError, TypeError) as exc:
            raise ProjectWorkspaceError(
                f"project metadata is unreadable ({type(exc).__name__})"
            ) from None
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ProjectWorkspaceError("unsupported project metadata schema")
        if data.get("id") != project_id:
            raise ProjectWorkspaceError("project metadata id mismatch")
        return data

    def _atomic_write(self, project_id: str, data: dict) -> None:
        path = self._metadata_path(project_id)
        encoded = json.dumps(data, ensure_ascii=False, indent=2)
        if len(encoded.encode("utf-8")) > MAX_METADATA_BYTES:
            raise ProjectWorkspaceError("project metadata exceeds size limit")
        if has_reparse_component(path) or has_reparse_component(path.parent):
            raise ProjectWorkspaceError("project metadata destination contains a redirected path")
        fd, temporary = tempfile.mkstemp(
            prefix=".project-", suffix=".tmp", dir=str(path.parent)
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            if has_reparse_component(path) or has_reparse_component(path.parent):
                raise ProjectWorkspaceError("project metadata destination changed while saving")
            os.replace(temporary, path)
        except ProjectWorkspaceError:
            managed_remove_file(temporary)
            raise
        except OSError as exc:
            managed_remove_file(temporary)
            raise ProjectWorkspaceError(
                f"could not save project metadata ({type(exc).__name__})"
            ) from None

    def create_project(
        self,
        name: str,
        *,
        description: str = "",
        instructions: str = "",
        project_id: str | None = None,
        tags: list[str] | None = None,
        skill_ids: list[str] | None = None,
    ) -> dict:
        """Create one isolated project. The caller supplies a display name."""
        display_name = _bounded_text(name, MAX_NAME_CHARS, "name", required=True)
        description = _bounded_text(description, MAX_DESCRIPTION_CHARS, "description")
        instructions = _bounded_text(
            instructions, MAX_INSTRUCTIONS_CHARS, "instructions"
        )
        pid = _safe_project_id(project_id or f"project-{uuid.uuid4().hex[:12]}")
        tag_values = self._normalize_labels(tags, MAX_TAGS, "tags")
        skill_values = self._normalize_labels(skill_ids, MAX_SKILLS, "skill_ids")
        with self._lock, path_lock(self.projects_root):
            if len(self.list_projects(include_archived=True)) >= MAX_PROJECTS:
                raise ProjectWorkspaceError(f"maximum project count is {MAX_PROJECTS}")
            directory = self._project_dir(pid, must_exist=False)
            if directory.exists():
                raise ProjectWorkspaceError(f"project already exists: {pid}")
            directory.mkdir(parents=False, exist_ok=False)
            (directory / "attachments").mkdir()
            now = _now_iso()
            data = {
                "schema_version": 1,
                "id": pid,
                "name": display_name,
                "description": description,
                "instructions": instructions,
                "status": "active",
                "created_at": now,
                "updated_at": now,
                "last_opened_at": "",
                "conversation_ids": [],
                "attachments": [],
                "links": [],
                "tags": tag_values,
                "skill_ids": skill_values,
                "memory_namespace": f"project:{pid}",
            }
            try:
                self._atomic_write(pid, data)
            except Exception:
                managed_remove_tree(directory)
                raise
            return dict(data)

    @staticmethod
    def _normalize_labels(values: list[str] | None, maximum: int, field: str) -> list[str]:
        output: list[str] = []
        for item in list(values or [])[:maximum]:
            text = str(item or "").strip()
            if not text or len(text) > 100 or any(ord(ch) < 32 for ch in text):
                raise ProjectWorkspaceError(f"invalid {field} entry")
            if text not in output:
                output.append(text)
        if len(list(values or [])) > maximum:
            raise ProjectWorkspaceError(f"too many {field}")
        return output

    def list_projects(self, *, include_archived: bool = False) -> list[dict]:
        """Return metadata only; project files are never read."""
        rows: list[dict] = []
        with self._lock, path_lock(self.projects_root):
            if has_reparse_component(self.projects_root):
                raise ProjectWorkspaceError("projects directory contains a redirected path")
            for path in sorted(self.projects_root.iterdir(), key=lambda p: p.name.casefold()):
                if has_reparse_component(path) or not path.is_dir():
                    continue
                try:
                    row = self._read(path.name)
                except ProjectWorkspaceError:
                    # An unreadable project is not silently repaired or overwritten.
                    continue
                if include_archived or row.get("status") != "archived":
                    rows.append(row)
        return rows

    def get_project(self, project_id: str, *, mark_opened: bool = False) -> dict:
        with self._lock, path_lock(self.projects_root):
            data = self._read(project_id)
            if mark_opened:
                data["last_opened_at"] = _now_iso()
                data["updated_at"] = data["last_opened_at"]
                self._atomic_write(project_id, data)
            return dict(data)

    def update_project(self, project_id: str, **changes: Any) -> dict:
        allowed = {"name", "description", "instructions", "status", "tags", "skill_ids"}
        unknown = set(changes) - allowed
        if unknown:
            raise ProjectWorkspaceError(f"unsupported project fields: {sorted(unknown)}")
        with self._lock, path_lock(self.projects_root):
            data = self._read(project_id)
            if "name" in changes:
                data["name"] = _bounded_text(
                    changes["name"], MAX_NAME_CHARS, "name", required=True
                )
            if "description" in changes:
                data["description"] = _bounded_text(
                    changes["description"], MAX_DESCRIPTION_CHARS, "description"
                )
            if "instructions" in changes:
                data["instructions"] = _bounded_text(
                    changes["instructions"], MAX_INSTRUCTIONS_CHARS, "instructions"
                )
            if "status" in changes:
                status = str(changes["status"] or "").strip()
                if status not in PROJECT_STATES:
                    raise ProjectWorkspaceError("invalid project status")
                data["status"] = status
            if "tags" in changes:
                data["tags"] = self._normalize_labels(changes["tags"], MAX_TAGS, "tags")
            if "skill_ids" in changes:
                data["skill_ids"] = self._normalize_labels(
                    changes["skill_ids"], MAX_SKILLS, "skill_ids"
                )
            data["updated_at"] = _now_iso()
            self._atomic_write(project_id, data)
            return dict(data)

    def add_conversation(self, project_id: str, conversation_id: str) -> dict:
        cid = _bounded_text(conversation_id, 120, "conversation_id", required=True)
        if any(ord(ch) < 32 for ch in cid):
            raise ProjectWorkspaceError("invalid conversation id")
        with self._lock, path_lock(self.projects_root):
            data = self._read(project_id)
            ids = list(data.get("conversation_ids", []))
            if cid not in ids:
                if len(ids) >= MAX_CONVERSATIONS:
                    raise ProjectWorkspaceError("too many project conversations")
                ids.append(cid)
                data["conversation_ids"] = ids
                data["updated_at"] = _now_iso()
                self._atomic_write(project_id, data)
            return dict(data)

    def remove_conversation(self, project_id: str, conversation_id: str) -> dict:
        """Remove one chat link when the user detaches the chat from this project."""
        cid = _bounded_text(conversation_id, 120, "conversation_id", required=True)
        if any(ord(ch) < 32 for ch in cid):
            raise ProjectWorkspaceError("invalid conversation id")
        with self._lock, path_lock(self.projects_root):
            data = self._read(project_id)
            ids = list(data.get("conversation_ids", []))
            if cid in ids:
                data["conversation_ids"] = [value for value in ids if value != cid]
                data["updated_at"] = _now_iso()
                self._atomic_write(project_id, data)
            return dict(data)

    def add_link(self, project_id: str, url: str, *, label: str = "") -> dict:
        safe_url = _safe_link(url)
        safe_label = _bounded_text(label, 160, "link label")
        with self._lock, path_lock(self.projects_root):
            data = self._read(project_id)
            links = list(data.get("links", []))
            if not any(row.get("url") == safe_url for row in links):
                if len(links) >= MAX_LINKS:
                    raise ProjectWorkspaceError("too many project links")
                links.append({"url": safe_url, "label": safe_label, "added_at": _now_iso()})
                data["links"] = links
                data["updated_at"] = _now_iso()
                self._atomic_write(project_id, data)
            return dict(data)

    def attachment_directory(self, project_id: str) -> Path:
        """Return this project's attachment directory after validating containment."""
        with self._lock, path_lock(self.projects_root):
            directory = self._project_dir(project_id) / "attachments"
            if has_reparse_component(directory):
                raise ProjectWorkspaceError("attachment directory contains a redirected path")
            directory.mkdir(exist_ok=True)
            if has_reparse_component(directory):
                raise ProjectWorkspaceError("attachment directory changed to a redirected path")
            if directory.resolve().parent != self._project_dir(project_id).resolve():
                raise ProjectWorkspaceError("attachment directory escapes project")
            return directory

    def add_attachment(
        self,
        project_id: str,
        source_path: str | Path,
        *,
        filename: str | None = None,
        replace: bool = False,
    ) -> dict:
        """Copy one explicitly selected local file into the project's private folder.

        This method does not upload, parse, execute, or send the file to a provider.
        """
        source = Path(source_path).expanduser()
        if has_reparse_component(source) or not source.is_file():
            raise ProjectWorkspaceError("selected attachment must be a regular file without redirected path components")
        try:
            size = source.stat().st_size
        except OSError:
            raise ProjectWorkspaceError("selected attachment cannot be read") from None
        if size < 0 or size > MAX_ATTACHMENT_BYTES:
            raise ProjectWorkspaceError("selected attachment exceeds the 50 MiB limit")
        safe_name = _safe_filename(filename or source.name)
        with self._lock, path_lock(self.projects_root):
            data = self._read(project_id)
            rows = list(data.get("attachments", []))
            existing = next((row for row in rows if row.get("filename") == safe_name), None)
            if existing and not replace:
                raise ProjectWorkspaceError("attachment already exists; explicit replace required")
            if not existing and len(rows) >= MAX_ATTACHMENTS:
                raise ProjectWorkspaceError("too many project attachments")
            directory = self.attachment_directory(project_id)
            destination = directory / safe_name
            if has_reparse_component(destination):
                raise ProjectWorkspaceError("attachment destination contains a redirected path")
            temporary = directory / f".{uuid.uuid4().hex}.tmp"
            try:
                if has_reparse_component(source) or has_reparse_component(temporary.parent):
                    raise ProjectWorkspaceError("attachment source or destination path was redirected")
                with source.open("rb") as src, temporary.open("xb") as dst:
                    source_info = os.fstat(src.fileno())
                    if not stat.S_ISREG(source_info.st_mode) or source_info.st_size > MAX_ATTACHMENT_BYTES:
                        raise ProjectWorkspaceError("selected attachment is not a bounded regular file")
                    copied = 0
                    while True:
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        copied += len(chunk)
                        if copied > MAX_ATTACHMENT_BYTES:
                            raise ProjectWorkspaceError("selected attachment exceeds the 50 MiB limit")
                        dst.write(chunk)
                    if os.fstat(src.fileno()).st_size != copied:
                        raise ProjectWorkspaceError("selected attachment changed while being copied")
                    dst.flush()
                    os.fsync(dst.fileno())
                if has_reparse_component(source):
                    raise ProjectWorkspaceError("attachment source changed to a redirected path")
                if has_reparse_component(destination) or has_reparse_component(temporary):
                    raise ProjectWorkspaceError("attachment destination changed to a redirected path")
                os.replace(temporary, destination)
            except ProjectWorkspaceError:
                temporary.unlink(missing_ok=True)
                raise
            except OSError as exc:
                temporary.unlink(missing_ok=True)
                raise ProjectWorkspaceError(
                    f"could not import attachment ({type(exc).__name__})"
                ) from None
            record = {
                "filename": safe_name,
                "relative_path": f"attachments/{safe_name}",
                "size_bytes": copied,
                "added_at": _now_iso(),
            }
            if existing:
                rows = [record if row.get("filename") == safe_name else row for row in rows]
            else:
                rows.append(record)
            data["attachments"] = rows
            data["updated_at"] = _now_iso()
            self._atomic_write(project_id, data)
            return dict(data)

    def remove_attachment(self, project_id: str, filename: str) -> dict:
        safe_name = _safe_filename(filename)
        with self._lock, path_lock(self.projects_root):
            data = self._read(project_id)
            rows = list(data.get("attachments", []))
            if not any(row.get("filename") == safe_name for row in rows):
                raise ProjectWorkspaceError("attachment not found")
            directory = self.attachment_directory(project_id)
            path = directory / safe_name
            if has_reparse_component(path):
                raise ProjectWorkspaceError("attachment contains a redirected path")
            if path.exists():
                path.unlink()
            data["attachments"] = [row for row in rows if row.get("filename") != safe_name]
            data["updated_at"] = _now_iso()
            self._atomic_write(project_id, data)
            return dict(data)

    def delete_project(self, project_id: str, *, confirm: bool = False) -> bool:
        """Permanently delete a project only after an explicit caller confirmation."""
        if confirm is not True:
            raise ProjectWorkspaceError("permanent deletion requires confirm=True")
        import luna_gate
        luna_gate.require(
            'fs_write',
            'حذف مشروع نهائيًا مع كل مرفقاته ومخرجاته من جذر التخزين المُدار',
            origin='user')
        with self._lock, path_lock(self.projects_root):
            directory = self._project_dir(project_id)
            # Refuse unexpected symlinks inside the project tree rather than traversing them.
            for path in directory.rglob("*"):
                if has_reparse_component(path):
                    raise ProjectWorkspaceError("project contains a redirected path; deletion refused")
            shutil.rmtree(directory)
            return True


__all__ = ["ProjectWorkspaceError", "ProjectWorkspaceStore", "PROJECT_STATES"]
