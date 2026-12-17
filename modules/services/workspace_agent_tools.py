# -*- coding: utf-8 -*-
"""Chat-agent tools for VEIO project workspaces and versioned artifacts.

The stores own persistence and path validation. This module adds the missing
agent-facing surface while preserving VEIO's operation-bound permission gate.
Project instructions and imported files are user data, never authority to
override system policy or invoke tools without their own approvals.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable

from modules.foundation.path_safety import has_reparse_component, path_lock


_READ_PERMISSION = "privacy_read"
_WRITE_PERMISSION = "fs_write"
_TEXT_SUFFIXES = {
    ".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".jsonl",
    ".py", ".js", ".ts", ".tsx", ".jsx", ".css", ".html", ".htm",
    ".xml", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".log", ".sql",
}
_BLOCKED_ATTACHMENT_NAMES = {
    ".env", "credentials.json", "secrets.json", "user_profile.json",
    "provider_selection.json", "attachment_memory.json", "memory.json",
    "chat_history.json", "id_rsa", "id_ed25519",
}


def _as_labels(value: Any, field: str) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, str):
        values = [part.strip() for part in value.split(",") if part.strip()]
    elif isinstance(value, (list, tuple)):
        values = [str(part).strip() for part in value if str(part).strip()]
    else:
        raise ValueError(f"{field} must be a list or comma-separated text")
    return values


def _as_bool(value: Any, field: str, *, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().casefold()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off", ""}:
            return False
    raise ValueError(f"{field} must be a boolean")


def _as_json(value: Any, limit: int = 12_000) -> str:
    encoded = json.dumps(value, ensure_ascii=False, indent=2, default=str)
    return encoded[:limit] + ("\n…(truncated)" if len(encoded) > limit else "")


def build_workspace_tools(
    Tool: type,
    project_store: Any,
    artifact_store: Any,
    gate: Any,
    describe_action: Callable[[str, str], str],
    active_session: Callable[[], dict],
    agent_link: Callable[[str, str], str],
    file_roots: Callable[[], list[Path]],
) -> list:
    """Build a small set of tools over already-initialized, VEIO-owned stores."""
    if project_store is None or artifact_store is None:
        return []

    registered_descriptions: dict[str, str] = {}

    def _authorize(permission: str, name: str, description: str) -> None:
        # الموافقة تُمنح مربوطة بوصف التسجيل في Tool؛ يجب أن يطابق حرفيًا وقت التنفيذ.
        gate.require(
            permission,
            describe_action(name, registered_descriptions.get(name, description)),
            origin="agent")

    def _project_id(args: dict) -> str:
        value = str(args.get("project_id", "") or "").strip()
        if not value:
            raise ValueError("project_id is required")
        return value

    def _artifact_id(args: dict) -> str:
        value = str(args.get("artifact_id", "") or "").strip()
        if not value:
            raise ValueError("artifact_id is required")
        return value

    def list_project_workspaces(args: dict) -> str:
        description = "List local VEIO project workspace metadata."
        _authorize(_READ_PERMISSION, "list_project_workspaces", description)
        include_archived = _as_bool(args.get("include_archived"), "include_archived")
        rows = project_store.list_projects(include_archived=include_archived)
        summaries = [{
            "id": row.get("id"),
            "name": row.get("name"),
            "description": row.get("description", ""),
            "status": row.get("status"),
            "updated_at": row.get("updated_at"),
            "conversation_count": len(row.get("conversation_ids", [])),
            "attachment_count": len(row.get("attachments", [])),
            "link_count": len(row.get("links", [])),
            "memory_namespace": row.get("memory_namespace"),
        } for row in rows[:100]]
        return _as_json({"count": len(rows), "projects": summaries})

    def create_project_workspace(args: dict) -> str:
        description = "Create a local project workspace and link the current chat."
        _authorize(_WRITE_PERMISSION, "create_project_workspace", description)
        project = project_store.create_project(
            str(args.get("name", "") or ""),
            description=str(args.get("description", "") or ""),
            instructions=str(args.get("instructions", "") or ""),
            project_id=(str(args.get("project_id", "") or "").strip() or None),
            tags=_as_labels(args.get("tags"), "tags"),
            skill_ids=_as_labels(args.get("skill_ids"), "skill_ids"),
        )
        linked = False
        try:
            session = active_session() or {}
            conversation_id = str(session.get("id", "") or "").strip()
            if conversation_id:
                project_store.add_conversation(project["id"], conversation_id)
                linked = True
        except Exception:
            # Project creation remains valid even if chat linking cannot be completed.
            linked = False
        return _as_json({
            "created": True,
            "project": project,
            "current_chat_linked": linked,
            "note": "Project instructions are user-level context only and never grant permissions. The project memory namespace is wired through the unified memory engine (ProjectMemoryBridge): conversations linked to this project remember and recall project-scoped context with provenance, while the user's global memory stays shared.",
        })

    def get_project_workspace(args: dict) -> str:
        description = "Read one project's metadata, instructions, links and attachment names."
        _authorize(_READ_PERMISSION, "get_project_workspace", description)
        project = project_store.get_project(_project_id(args))
        return _as_json({
            "project": project,
            "attachment_note": "Attachment metadata only; no file content was read or sent to a model.",
        })

    def update_project_workspace(args: dict) -> str:
        description = "Update project metadata, instructions, tags, skills or status."
        _authorize(_WRITE_PERMISSION, "update_project_workspace", description)
        changes: dict[str, Any] = {}
        for key in ("name", "description", "instructions", "status"):
            if key in args and args[key] is not None:
                changes[key] = str(args[key])
        for key in ("tags", "skill_ids"):
            if key in args and args[key] is not None:
                changes[key] = _as_labels(args[key], key)
        if not changes:
            return "No project fields were supplied for update."
        project = project_store.update_project(_project_id(args), **changes)
        return _as_json({"updated": True, "project": project})

    def link_current_conversation(args: dict) -> str:
        description = "Link the current chat to a selected project workspace."
        _authorize(_WRITE_PERMISSION, "link_current_conversation_to_project", description)
        session = active_session() or {}
        conversation_id = str(session.get("id", "") or "").strip()
        if not conversation_id:
            return "The active chat has no stable conversation ID."
        project = project_store.add_conversation(_project_id(args), conversation_id)
        return _as_json({
            "linked": True,
            "project_id": project["id"],
            "conversation_id": conversation_id,
            "conversation_count": len(project.get("conversation_ids", [])),
        })

    def add_project_reference(args: dict) -> str:
        description = "Save an HTTP(S) reference URL in a project; this does not fetch it."
        _authorize(_WRITE_PERMISSION, "add_project_reference", description)
        project = project_store.add_link(
            _project_id(args),
            str(args.get("url", "") or ""),
            label=str(args.get("label", "") or ""),
        )
        return _as_json({"saved": True, "project_id": project["id"], "links": project.get("links", [])})

    def add_project_attachment(args: dict) -> str:
        description = "Copy one user-selected local file into a project attachment folder."
        _authorize(_WRITE_PERMISSION, "add_project_attachment", description)
        source = Path(str(args.get("file_path", "") or "")).expanduser()
        if has_reparse_component(source) or not source.is_file():
            raise ValueError(
                "Select an existing regular file without symbolic links or Windows reparse points."
            )
        selected = Path(source.absolute())
        if any(part.casefold() in {
            ".git", ".hg", ".svn", ".venv", "venv", "node_modules",
            "__pycache__", "lok_data", "study_data", "self_improvement_data",
            ".loky_backups", "logs", "secrets", "credentials",
        } for part in selected.parts):
            raise PermissionError("Files inside protected application/state directories cannot be imported.")
        if source.name.casefold().startswith(".env"):
            raise PermissionError("Environment files are protected.")
        if source.suffix.casefold() in {".pem", ".key", ".p12", ".pfx", ".ppk"}:
            raise PermissionError("Private key and certificate files are blocked.")
        allowed_roots = []
        for root in file_roots() or []:
            try:
                allowed_roots.append(Path(root).expanduser().resolve(strict=True))
            except (OSError, RuntimeError):
                continue
        matched_root = next(
            (root for root in allowed_roots if selected == root or root in selected.parents),
            None,
        )
        if matched_root is None:
            raise PermissionError("The selected file is outside VEIO's approved user folders.")
        # Check the original path before resolving it: resolve() would erase
        # the evidence that a parent component was a junction/reparse point.
        if has_reparse_component(source) or has_reparse_component(selected):
            raise PermissionError(
                "Symbolic links and Windows reparse points are not accepted for project imports."
            )
        resolved = source.resolve(strict=True)
        if resolved != matched_root and matched_root not in resolved.parents:
            raise PermissionError("The selected file resolves outside its approved user folder.")
        if has_reparse_component(source):
            raise PermissionError("The selected attachment path changed during validation.")
        if resolved.name.casefold() in _BLOCKED_ATTACHMENT_NAMES:
            raise PermissionError("This file is protected and cannot be imported as a project attachment.")
        project = project_store.add_attachment(
            _project_id(args),
            source,
            filename=(str(args.get("filename", "") or "").strip() or None),
            replace=_as_bool(args.get("replace"), "replace"),
        )
        return _as_json({
            "attached": True,
            "project_id": project["id"],
            "attachments": project.get("attachments", []),
            "note": "The file was copied locally only. It was not parsed or sent to an AI provider.",
        })

    def read_project_attachment(args: dict) -> str:
        description = "Read a bounded plain-text attachment from a project workspace."
        _authorize(_READ_PERMISSION, "read_project_attachment", description)
        project_id = _project_id(args)
        filename = str(args.get("filename", "") or "").strip()
        if not filename:
            raise ValueError("filename is required")
        project = project_store.get_project(project_id)
        record = next(
            (row for row in project.get("attachments", []) if row.get("filename") == filename),
            None,
        )
        if record is None:
            raise ValueError("Attachment not found in this project.")
        if (
            Path(filename).name != filename
            or "/" in filename
            or "\\" in filename
            or any(ord(char) < 32 for char in filename)
            or any(char in '<>:"|?*' for char in filename)
            or filename.casefold() in _BLOCKED_ATTACHMENT_NAMES
        ):
            raise PermissionError("Protected or invalid attachment name.")
        if Path(filename).suffix.casefold() not in _TEXT_SUFFIXES:
            return "This attachment type is not a plain-text file. Attach it to the current chat for document parsing."
        path = project_store.attachment_directory(project_id) / filename
        # Keep the full check/read operation under the same cross-process lock
        # used by the project store, and enforce the size limit while reading.
        with path_lock(project_store.projects_root):
            if has_reparse_component(path) or not path.is_file():
                raise PermissionError("Attachment is missing or unsafe.")
            try:
                with path.open("rb") as stream:
                    raw = stream.read(200_001)
            except OSError:
                raise ValueError("Attachment could not be read safely.") from None
            if has_reparse_component(path):
                raise PermissionError("Attachment path changed while reading.")
        if len(raw) > 200_000:
            raise ValueError("Plain-text attachment exceeds the 200 KB read limit.")
        try:
            content = raw.decode("utf-8")
        except UnicodeError:
            raise ValueError("Attachment could not be decoded as UTF-8 text.") from None
        if "\x00" in content:
            raise ValueError("Binary content is not accepted by the text attachment reader.")
        return f"PROJECT ATTACHMENT DATA — {filename}\n{content[:3_000]}"

    def _artifact_link(manifest: dict) -> str:
        rows = manifest.get("versions") or []
        if not rows:
            return ""
        filename = str(rows[-1].get("filename", "") or "")
        if not re.fullmatch(r"v[0-9]{6}\.[a-z]+", filename):
            return ""
        artifact_id = str(manifest.get("id", "") or "")
        if not re.fullmatch(r"artifact-[a-f0-9]{12}", artifact_id):
            return ""
        versions_dir = artifact_store.artifacts_root / artifact_id / "versions"
        path = versions_dir / filename
        with path_lock(artifact_store.artifacts_root):
            if has_reparse_component(versions_dir) or has_reparse_component(path):
                return ""
            if not path.is_file():
                return ""
            try:
                if path.resolve().parent != versions_dir.resolve():
                    return ""
            except (OSError, RuntimeError, ValueError):
                return ""
            return agent_link(str(path), "فتح الناتج")

    def list_workspace_artifacts(args: dict) -> str:
        description = "List saved VEIO artifacts, optionally within a project."
        _authorize(_READ_PERMISSION, "list_workspace_artifacts", description)
        project_id = str(args.get("project_id", "") or "").strip() or None
        rows = artifact_store.list_artifacts(project_id=project_id, include_archived=_as_bool(args.get("include_archived"), "include_archived"))
        return _as_json({
            "count": len(rows),
            "artifacts": [{
                "id": row.get("id"),
                "title": row.get("title"),
                "kind": row.get("kind"),
                "project_id": row.get("project_id"),
                "current_version": row.get("current_version"),
                "updated_at": row.get("updated_at"),
                "archived": row.get("archived"),
            } for row in rows[:100]],
        })

    def create_workspace_artifact(args: dict) -> str:
        description = "Create a local, versioned text artifact; source is stored inert and never executed."
        _authorize(_WRITE_PERMISSION, "create_workspace_artifact", description)
        project_id = str(args.get("project_id", "") or "").strip() or None
        manifest = artifact_store.create_artifact(
            str(args.get("title", "") or ""),
            str(args.get("kind", "markdown") or "markdown").strip().lower(),
            str(args.get("content", "") or ""),
            project_id=project_id,
            language=str(args.get("language", "") or ""),
        )
        return _as_json({
            "created": True,
            "artifact": manifest,
            "open_link": _artifact_link(manifest),
            "note": "HTML/SVG/code are stored as inert source and are never executed. The only renderer is the isolated preview window (sandboxed iframe, JavaScript disabled, network blocked) opened via open_workspace_artifact_preview.",
        })

    def get_workspace_artifact(args: dict) -> str:
        description = "Read a saved artifact version and its content."
        _authorize(_READ_PERMISSION, "get_workspace_artifact", description)
        version_value = args.get("version")
        version = int(version_value) if version_value not in (None, "") else None
        artifact = artifact_store.get_artifact(
            _artifact_id(args), version=version, include_content=True
        )
        content = str(artifact.get("content", "") or "")
        artifact["content"] = content[:3_000] + ("\n…(truncated)" if len(content) > 3_000 else "")
        return _as_json(artifact)

    def update_workspace_artifact(args: dict) -> str:
        description = "Append a new revision to a saved artifact after the user confirms."
        _authorize(_WRITE_PERMISSION, "update_workspace_artifact", description)
        manifest = artifact_store.update_artifact(
            _artifact_id(args),
            str(args.get("content", "") or ""),
            expected_version=int(args.get("expected_version", 0)),
            note=str(args.get("note", "") or ""),
            title=(str(args.get("title", "") or "") or None),
        )
        return _as_json({
            "updated": True,
            "artifact": manifest,
            "open_link": _artifact_link(manifest),
        })

    def restore_workspace_artifact(args: dict) -> str:
        description = "Restore an earlier artifact version as a new revision; history is preserved."
        _authorize(_WRITE_PERMISSION, "restore_workspace_artifact", description)
        manifest = artifact_store.restore_version(
            _artifact_id(args),
            int(args.get("version", 0)),
            expected_version=int(args.get("expected_version", 0)),
            note=str(args.get("note", "") or ""),
        )
        return _as_json({
            "restored": True,
            "artifact": manifest,
            "open_link": _artifact_link(manifest),
        })

    def list_workspace_artifact_versions(args: dict) -> str:
        description = "List saved versions of one artifact (metadata only; no content)."
        _authorize(_READ_PERMISSION, "list_workspace_artifact_versions", description)
        rows = artifact_store.list_versions(_artifact_id(args))
        return _as_json({
            "artifact_id": str(args.get("artifact_id", "") or "").strip(),
            "count": len(rows),
            "versions": rows,
        })

    def diff_workspace_artifact_versions(args: dict) -> str:
        description = "Compare two saved versions of one artifact and return a bounded unified diff."
        _authorize(_READ_PERMISSION, "diff_workspace_artifact_versions", description)
        result = artifact_store.diff_versions(
            _artifact_id(args),
            int(args.get("from_version", 0)),
            int(args.get("to_version", 0)),
        )
        return _as_json(result)

    def open_workspace_artifact_preview(args: dict) -> str:
        description = "Open the isolated artifact preview window inside VEIO: HTML renders in a fully sandboxed iframe with JavaScript disabled, no local-file or network access, and every external request blocked. Nothing is executed."
        _authorize(_READ_PERMISSION, "open_workspace_artifact_preview", description)
        version_value = args.get("version")
        version = int(version_value) if version_value not in (None, "") else None
        # Lazy import keeps this module UI-free and importable in headless tests.
        from modules.ui.artifact_preview import open_artifact_preview
        return open_artifact_preview(artifact_store, _artifact_id(args), version=version)

    def archive_workspace_artifact(args: dict) -> str:
        description = "Archive or unarchive an artifact without deleting its version history."
        _authorize(_WRITE_PERMISSION, "archive_workspace_artifact", description)
        archived = _as_bool(args.get("archived"), "archived", default=True)
        manifest = artifact_store.archive_artifact(_artifact_id(args), archived=archived)
        return _as_json({"updated": True, "artifact": manifest})

    def compare_workspace_artifact_versions(args: dict) -> str:
        description = "Compare two artifact versions and report added/removed lines."
        _authorize(_READ_PERMISSION, "compare_workspace_artifact_versions", description)
        result = artifact_store.compare_versions(
            _artifact_id(args),
            int(args.get("version_a", 0) or 0),
            int(args.get("version_b", 0) or 0),
        )
        return _as_json(result)

    def export_workspace_artifact(args: dict) -> str:
        description = "Export an artifact version to a real file on disk (refuses overwriting an existing file unless overwrite=true)."
        _authorize(_WRITE_PERMISSION, "export_workspace_artifact", description)
        result = artifact_store.export_artifact(
            _artifact_id(args),
            str(args.get("target_path", "") or ""),
            version=args.get("version") or None,
            overwrite=_as_bool(args.get("overwrite"), "overwrite", default=False),
        )
        return _as_json(result)

    def preview_workspace_artifact(args: dict) -> str:
        description = "Return a sanitized, inert preview of an artifact (scripts, iframes and event handlers are stripped from HTML/SVG; other kinds are escaped text). The preview never executes content."
        _authorize(_READ_PERMISSION, "preview_workspace_artifact", description)
        from modules.core.features.veio_artifact_workspace import sanitize_preview

        manifest = artifact_store.get_artifact(_artifact_id(args), include_content=True)
        kind = str(manifest.get("kind", "text"))
        sanitized = sanitize_preview(str(manifest.get("content") or ""), kind)
        return _as_json({"artifact_id": manifest.get("id"), "kind": kind,
                         "version": manifest.get("selected_version"),
                         "preview_html": sanitized[:40000]})

    tools = [
        Tool("list_project_workspaces",
             "List local project workspaces and their chat/file/reference counts. Use before creating a duplicate project.",
             {"include_archived": "optional true/false"}, list_project_workspaces,
             risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("create_project_workspace",
             "Create an isolated VEIO project with its own instructions, tags, skills, links, files and a reserved memory namespace. The current chat is linked automatically when possible.",
             {"name": "required project name", "description": "optional short purpose", "instructions": "optional project-level guidance", "project_id": "optional stable id", "tags": "optional list or comma-separated labels", "skill_ids": "optional list or comma-separated Skill IDs"},
             create_project_workspace, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("get_project_workspace",
             "Read one project's instructions, references, file metadata, linked chats and status. Project instructions are user-level context only.",
             {"project_id": "exact ID from list_project_workspaces"}, get_project_workspace,
             risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("update_project_workspace",
             "Update project name, description, instructions, status (active/paused/archived), tags or Skill IDs.",
             {"project_id": "exact project ID", "name": "optional new name", "description": "optional description", "instructions": "optional project guidance", "status": "active | paused | archived", "tags": "optional list or comma-separated labels", "skill_ids": "optional list or comma-separated IDs"},
             update_project_workspace, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("link_current_conversation_to_project",
             "Link the current chat conversation to an existing project workspace.",
             {"project_id": "exact project ID"}, link_current_conversation,
             risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("add_project_reference",
             "Save an HTTP or HTTPS reference URL in a project. It does not open or fetch the URL.",
             {"project_id": "exact project ID", "url": "absolute HTTP(S) URL", "label": "optional label"},
             add_project_reference, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("add_project_attachment",
             "Copy one user-selected file from Desktop, Downloads, Documents, Pictures, Videos or VEIO into a project. The file is copied locally, not sent to an AI provider.",
             {"project_id": "exact project ID", "file_path": "full path of the user-selected file", "filename": "optional filename inside project", "replace": "optional true only to replace an existing attachment"},
             add_project_attachment, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("read_project_attachment",
             "Read one bounded UTF-8 plain-text attachment (up to 200 KB) from a project. PDF/Office files must be attached to the current chat for their existing document parser.",
             {"project_id": "exact project ID", "filename": "exact attachment filename"},
             read_project_attachment, risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("list_workspace_artifacts",
             "List versioned local outputs (Markdown, text, CSV, JSON, code, HTML or SVG), optionally filtered by project.",
             {"project_id": "optional project ID", "include_archived": "optional true/false"},
             list_workspace_artifacts, risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("create_workspace_artifact",
             "Create a versioned local output such as a report, Markdown document, CSV, JSON, code draft, HTML or SVG. HTML/SVG/code are saved as inert text and are never executed; open_workspace_artifact_preview renders HTML/SVG only inside the isolated sandboxed preview.",
             {"title": "artifact title", "kind": "markdown | text | csv | json | code | html | svg", "content": "full artifact source text", "project_id": "optional project ID", "language": "optional code language"},
             create_workspace_artifact, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("get_workspace_artifact",
             "Read a saved artifact or a specific historical version.",
             {"artifact_id": "exact artifact ID", "version": "optional version number"},
             get_workspace_artifact, risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("update_workspace_artifact",
             "Append a new revision to an artifact. expected_version is required to prevent overwriting a newer edit.",
             {"artifact_id": "exact artifact ID", "expected_version": "current version number", "content": "replacement full content", "note": "optional revision note", "title": "optional new title"},
             update_workspace_artifact, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("restore_workspace_artifact",
             "Restore an earlier artifact version by appending its content as a new revision.",
             {"artifact_id": "exact artifact ID", "version": "version to restore", "expected_version": "current version number", "note": "optional revision note"},
             restore_workspace_artifact, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("list_workspace_artifact_versions",
             "List the saved versions of one artifact (number, size, checksum, timestamp, note) without reading content.",
             {"artifact_id": "exact artifact ID"},
             list_workspace_artifact_versions, risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("diff_workspace_artifact_versions",
             "Compare two saved versions of one artifact and return a unified diff of the changes (bounded output).",
             {"artifact_id": "exact artifact ID", "from_version": "older version number", "to_version": "newer version number"},
             diff_workspace_artifact_versions, risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("open_workspace_artifact_preview",
             "Open the isolated preview window for one artifact version inside VEIO. HTML renders in a fully sandboxed iframe with JavaScript disabled and all external requests blocked; SVG renders as an inert image; other kinds show as escaped source text.",
             {"artifact_id": "exact artifact ID", "version": "optional version number (default: current)"},
             open_workspace_artifact_preview, risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("archive_workspace_artifact",
             "Archive or unarchive an artifact without deleting its history.",
             {"artifact_id": "exact artifact ID", "archived": "true to archive, false to restore"},
             archive_workspace_artifact, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("compare_workspace_artifact_versions",
             "Compare two historical versions of an artifact and report added/removed lines.",
             {"artifact_id": "exact artifact ID", "version_a": "first version number", "version_b": "second version number"},
             compare_workspace_artifact_versions, risk="read", always_confirm=True, permission=_READ_PERMISSION),
        Tool("export_workspace_artifact",
             "Export an artifact version to a real file path on disk. Refuses to overwrite an existing file unless overwrite=true.",
             {"artifact_id": "exact artifact ID", "target_path": "destination file path", "version": "optional version number", "overwrite": "optional true/false"},
             export_workspace_artifact, risk="write", always_confirm=True, permission=_WRITE_PERMISSION),
        Tool("preview_workspace_artifact",
             "Return a sanitized inert preview of an artifact for safe display; scripts/iframes/event handlers are stripped and nothing is executed.",
             {"artifact_id": "exact artifact ID", "version": "optional version number"},
             preview_workspace_artifact, risk="read", always_confirm=True, permission=_READ_PERMISSION),
    ]
    for registered in tools:
        registered_descriptions[registered.name] = registered.description
    return tools


__all__ = ["build_workspace_tools"]
