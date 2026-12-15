# -*- coding: utf-8 -*-
"""VEIO Artifact Workspace — versioned, editable outputs stored as inert content.

This is a VEIO-native foundation for the Artifacts/Canvas workflow pattern.
It stores documents, code, tables, JSON, HTML and SVG as versioned text files.
It does NOT render HTML/SVG, execute code, evaluate formulas, or publish content.
The only allowed renderer is modules/ui/artifact_preview.py, which must keep
its own sandbox: sandboxed iframe, JavaScript disabled, no local/network access.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import tempfile
import threading

from modules.foundation.path_safety import has_reparse_component, path_lock

from modules.core.core_foundation.loky_foundation import managed_remove_file, managed_remove_tree
import time
import uuid
from pathlib import Path
from typing import Any

ARTIFACT_TYPES = {
    "markdown": "md",
    "text": "txt",
    "code": "code",
    "json": "json",
    "csv": "csv",
    "html": "html",
    "svg": "svg",
}
MAX_ARTIFACTS = 500
MAX_TITLE_CHARS = 160
MAX_CONTENT_BYTES = 2 * 1024 * 1024
MAX_VERSIONS = 100
MAX_MANIFEST_BYTES = 256 * 1024
MAX_DIFF_LINES = 4000
ARTIFACT_ID_RE = re.compile(r"^artifact-[a-f0-9]{12}$")


class ArtifactWorkspaceError(ValueError):
    """Invalid artifact request or unsafe artifact storage state."""


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


def _artifact_id(value: Any) -> str:
    artifact_id = str(value or "").strip()
    if not ARTIFACT_ID_RE.fullmatch(artifact_id):
        raise ArtifactWorkspaceError("invalid artifact id")
    return artifact_id


def _validate_content(kind: str, content: Any) -> tuple[str, bytes]:
    if kind not in ARTIFACT_TYPES:
        raise ArtifactWorkspaceError(f"unsupported artifact type: {kind}")
    if not isinstance(content, str):
        raise ArtifactWorkspaceError("artifact content must be text")
    encoded = content.encode("utf-8")
    if len(encoded) > MAX_CONTENT_BYTES:
        raise ArtifactWorkspaceError("artifact exceeds the 2 MiB content limit")
    if "\x00" in content:
        raise ArtifactWorkspaceError("binary/null bytes are not allowed in text artifacts")
    if kind == "json":
        try:
            json.loads(content)
        except ValueError:
            raise ArtifactWorkspaceError("JSON artifact content is not valid JSON") from None
    return content, encoded


class ArtifactWorkspaceStore:
    """Versioned artifact content store; updates use optimistic version checks."""

    def __init__(self, root: str | Path, *, project_store=None):
        raw_root = Path(root).expanduser()
        with path_lock(raw_root):
            if has_reparse_component(raw_root):
                raise ArtifactWorkspaceError("artifact root contains a redirected path")
            raw_root.mkdir(parents=True, exist_ok=True)
            if has_reparse_component(raw_root):
                raise ArtifactWorkspaceError("artifact root changed to a redirected path")
            self.root = raw_root.resolve()
            self.artifacts_root = self.root / "artifacts"
            if has_reparse_component(self.artifacts_root):
                raise ArtifactWorkspaceError("artifacts directory contains a redirected path")
            self.artifacts_root.mkdir(parents=True, exist_ok=True)
            if has_reparse_component(self.artifacts_root):
                raise ArtifactWorkspaceError("artifacts directory changed to a redirected path")
            if self.artifacts_root.resolve().parent != self.root:
                raise ArtifactWorkspaceError("artifacts directory escapes root")
        self.project_store = project_store
        self._lock = threading.RLock()

    def _directory(self, artifact_id: str, *, must_exist: bool = True) -> Path:
        artifact_id = _artifact_id(artifact_id)
        directory = self.artifacts_root / artifact_id
        if has_reparse_component(directory):
            raise ArtifactWorkspaceError("artifact directory contains a redirected path")
        if must_exist and not directory.is_dir():
            raise ArtifactWorkspaceError("artifact not found")
        if directory.exists() and directory.resolve().parent != self.artifacts_root.resolve():
            raise ArtifactWorkspaceError("artifact directory escapes root")
        return directory

    def _manifest_path(self, artifact_id: str) -> Path:
        path = self._directory(artifact_id) / "manifest.json"
        if has_reparse_component(path):
            raise ArtifactWorkspaceError("artifact manifest contains a redirected path")
        return path

    def _read_manifest(self, artifact_id: str) -> dict:
        path = self._manifest_path(artifact_id)
        try:
            if has_reparse_component(path):
                raise ArtifactWorkspaceError("artifact manifest path was redirected")
            if path.stat().st_size > MAX_MANIFEST_BYTES:
                raise ArtifactWorkspaceError("artifact manifest exceeds size limit")
            with path.open("rb") as stream:
                raw = stream.read(MAX_MANIFEST_BYTES + 1)
            if len(raw) > MAX_MANIFEST_BYTES:
                raise ArtifactWorkspaceError("artifact manifest exceeds size limit")
            data = json.loads(raw.decode("utf-8"))
            if has_reparse_component(path):
                raise ArtifactWorkspaceError("artifact manifest path changed while reading")
        except ArtifactWorkspaceError:
            raise
        except (OSError, ValueError, TypeError):
            raise ArtifactWorkspaceError("artifact manifest is unreadable") from None
        if (
            not isinstance(data, dict)
            or data.get("schema_version") != 1
            or data.get("id") != artifact_id
            or data.get("kind") not in ARTIFACT_TYPES
        ):
            raise ArtifactWorkspaceError("invalid artifact manifest schema")
        return data

    @staticmethod
    def _atomic_write(path: Path, data: bytes) -> None:
        if has_reparse_component(path) or has_reparse_component(path.parent):
            raise ArtifactWorkspaceError("artifact destination contains a redirected path")
        fd, temporary = tempfile.mkstemp(
            prefix=".veio-artifact-", suffix=".tmp", dir=str(path.parent)
        )
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            if has_reparse_component(path) or has_reparse_component(path.parent):
                raise ArtifactWorkspaceError("artifact destination changed while saving")
            os.replace(temporary, path)
        except ArtifactWorkspaceError:
            managed_remove_file(temporary)
            raise
        except OSError as exc:
            managed_remove_file(temporary)
            raise ArtifactWorkspaceError(
                f"could not save artifact ({type(exc).__name__})"
            ) from None

    def _write_manifest(self, artifact_id: str, manifest: dict) -> None:
        encoded = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
        if len(encoded) > MAX_MANIFEST_BYTES:
            raise ArtifactWorkspaceError("artifact manifest exceeds size limit")
        self._atomic_write(self._manifest_path(artifact_id), encoded)

    def _version_path(self, artifact_id: str, version: int) -> Path:
        manifest = self._read_manifest(artifact_id)
        filename = next(
            (row.get("filename") for row in manifest.get("versions", [])
             if row.get("version") == version),
            None,
        )
        if not isinstance(filename, str) or not re.fullmatch(r"v[0-9]{6}\.[a-z]+", filename):
            raise ArtifactWorkspaceError("artifact version record is invalid")
        directory = self._directory(artifact_id) / "versions"
        if has_reparse_component(directory):
            raise ArtifactWorkspaceError("artifact versions directory contains a redirected path")
        path = directory / filename
        if has_reparse_component(path) or not path.is_file():
            raise ArtifactWorkspaceError("artifact version file is missing or unsafe")
        if path.resolve().parent != directory.resolve():
            raise ArtifactWorkspaceError("artifact version escapes its directory")
        return path

    def _read_version(self, artifact_id: str, version: int) -> str:
        path = self._version_path(artifact_id, version)
        try:
            if has_reparse_component(path):
                raise ArtifactWorkspaceError("artifact version path was redirected")
            with path.open("rb") as stream:
                raw = stream.read(MAX_CONTENT_BYTES + 1)
            if has_reparse_component(path):
                raise ArtifactWorkspaceError("artifact version path changed while reading")
            if len(raw) > MAX_CONTENT_BYTES:
                raise ArtifactWorkspaceError("artifact version exceeds size limit")
            return raw.decode("utf-8")
        except ArtifactWorkspaceError:
            raise
        except (OSError, UnicodeError):
            raise ArtifactWorkspaceError("artifact version is unreadable") from None

    def create_artifact(
        self,
        title: str,
        kind: str,
        content: str,
        *,
        project_id: str | None = None,
        language: str = "",
    ) -> dict:
        title = str(title or "").strip()
        if not title or len(title) > MAX_TITLE_CHARS:
            raise ArtifactWorkspaceError("artifact title must contain 1-160 characters")
        _, encoded = _validate_content(kind, content)
        if project_id is not None:
            if self.project_store is None:
                raise ArtifactWorkspaceError("project_store is required for project artifacts")
            self.project_store.get_project(project_id)
        language = str(language or "").strip()
        if len(language) > 60:
            raise ArtifactWorkspaceError("language label is too long")
        artifact_id = f"artifact-{uuid.uuid4().hex[:12]}"
        with self._lock, path_lock(self.artifacts_root):
            current = sum(
                1 for p in self.artifacts_root.iterdir()
                if p.is_dir() and not has_reparse_component(p)
            )
            if current >= MAX_ARTIFACTS:
                raise ArtifactWorkspaceError(f"maximum artifact count is {MAX_ARTIFACTS}")
            directory = self._directory(artifact_id, must_exist=False)
            directory.mkdir(parents=False, exist_ok=False)
            versions_dir = directory / "versions"
            versions_dir.mkdir()
            filename = f"v000001.{ARTIFACT_TYPES[kind]}"
            version_path = versions_dir / filename
            now = _now_iso()
            manifest = {
                "schema_version": 1,
                "id": artifact_id,
                "title": title,
                "kind": kind,
                "language": language,
                "project_id": str(project_id) if project_id else None,
                "created_at": now,
                "updated_at": now,
                "archived": False,
                "current_version": 1,
                "content_policy": "inert_source_only",
                "versions": [{
                    "version": 1,
                    "filename": filename,
                    "bytes": len(encoded),
                    "sha256": hashlib.sha256(encoded).hexdigest(),
                    "created_at": now,
                    "note": "initial",
                }],
            }
            try:
                self._atomic_write(version_path, encoded)
                self._write_manifest(artifact_id, manifest)
            except Exception:
                managed_remove_tree(directory)
                raise
            return dict(manifest)

    def update_artifact(
        self,
        artifact_id: str,
        content: str,
        *,
        expected_version: int,
        note: str = "",
        title: str | None = None,
    ) -> dict:
        """Append an immutable revision; stale editors are rejected."""
        note = str(note or "").strip()[:300]
        with self._lock, path_lock(self.artifacts_root):
            manifest = self._read_manifest(artifact_id)
            if manifest.get("archived"):
                raise ArtifactWorkspaceError("archived artifacts cannot be edited")
            current = int(manifest.get("current_version", 0))
            if int(expected_version) != current:
                raise ArtifactWorkspaceError(
                    f"stale artifact version: expected {current}, got {expected_version}"
                )
            if len(manifest.get("versions", [])) >= MAX_VERSIONS:
                raise ArtifactWorkspaceError(f"maximum version count is {MAX_VERSIONS}")
            _, encoded = _validate_content(manifest["kind"], content)
            if title is not None:
                clean_title = str(title or "").strip()
                if not clean_title or len(clean_title) > MAX_TITLE_CHARS:
                    raise ArtifactWorkspaceError("artifact title must contain 1-160 characters")
                manifest["title"] = clean_title
            next_version = current + 1
            filename = f"v{next_version:06d}.{ARTIFACT_TYPES[manifest['kind']]}"
            directory = self._directory(artifact_id) / "versions"
            if has_reparse_component(directory):
                raise ArtifactWorkspaceError("artifact versions directory contains a redirected path")
            path = directory / filename
            now = _now_iso()
            self._atomic_write(path, encoded)
            manifest["versions"].append({
                "version": next_version,
                "filename": filename,
                "bytes": len(encoded),
                "sha256": hashlib.sha256(encoded).hexdigest(),
                "created_at": now,
                "note": note,
            })
            manifest["current_version"] = next_version
            manifest["updated_at"] = now
            self._write_manifest(artifact_id, manifest)
            return dict(manifest)

    def get_artifact(
        self,
        artifact_id: str,
        *,
        version: int | None = None,
        include_content: bool = True,
    ) -> dict:
        with self._lock, path_lock(self.artifacts_root):
            manifest = self._read_manifest(artifact_id)
            selected = int(version or manifest["current_version"])
            row = next(
                (item for item in manifest["versions"] if item["version"] == selected),
                None,
            )
            if row is None:
                raise ArtifactWorkspaceError("artifact version not found")
            result = dict(manifest)
            result["selected_version"] = selected
            result["content"] = self._read_version(artifact_id, selected) if include_content else None
            return result

    def list_artifacts(
        self,
        *,
        project_id: str | None = None,
        include_archived: bool = False,
    ) -> list[dict]:
        rows = []
        with self._lock, path_lock(self.artifacts_root):
            if has_reparse_component(self.artifacts_root):
                raise ArtifactWorkspaceError("artifacts directory contains a redirected path")
            for directory in sorted(self.artifacts_root.iterdir(), key=lambda p: p.name):
                if has_reparse_component(directory) or not directory.is_dir():
                    continue
                try:
                    manifest = self._read_manifest(directory.name)
                except ArtifactWorkspaceError:
                    continue
                if project_id is not None and manifest.get("project_id") != project_id:
                    continue
                if include_archived or not manifest.get("archived"):
                    rows.append(dict(manifest))
        return rows

    def list_versions(self, artifact_id: str) -> list[dict]:
        """Version metadata (number, size, checksum, timestamp, note) without content."""
        with self._lock, path_lock(self.artifacts_root):
            manifest = self._read_manifest(artifact_id)
            rows = []
            for item in manifest.get("versions", []):
                rows.append({
                    "version": item.get("version"),
                    "bytes": item.get("bytes"),
                    "sha256": item.get("sha256"),
                    "created_at": item.get("created_at"),
                    "note": item.get("note", ""),
                })
            return rows

    def diff_versions(self, artifact_id: str, from_version: int, to_version: int) -> dict:
        """Unified diff between two saved versions; bounded output, never executed."""
        from_version = int(from_version)
        to_version = int(to_version)
        if from_version == to_version:
            raise ArtifactWorkspaceError("diff requires two different versions")
        with self._lock, path_lock(self.artifacts_root):
            from_content = self._read_version(artifact_id, from_version)
            to_content = self._read_version(artifact_id, to_version)
            lines = list(difflib.unified_diff(
                from_content.splitlines(keepends=True),
                to_content.splitlines(keepends=True),
                fromfile=f"v{from_version:06d}",
                tofile=f"v{to_version:06d}",
            ))
            truncated = len(lines) > MAX_DIFF_LINES
            if truncated:
                lines = lines[:MAX_DIFF_LINES]
            return {
                "artifact_id": _artifact_id(artifact_id),
                "from_version": from_version,
                "to_version": to_version,
                "truncated": truncated,
                "diff": "".join(lines),
            }

    def restore_version(
        self,
        artifact_id: str,
        version: int,
        *,
        expected_version: int,
        note: str = "",
    ) -> dict:
        """Restore by appending the old content as a new version; history is never erased."""
        old_content = self.get_artifact(
            artifact_id, version=version, include_content=True
        )["content"]
        return self.update_artifact(
            artifact_id,
            old_content,
            expected_version=expected_version,
            note=note or f"restored from version {version}",
        )

    def archive_artifact(self, artifact_id: str, *, archived: bool = True) -> dict:
        with self._lock, path_lock(self.artifacts_root):
            manifest = self._read_manifest(artifact_id)
            manifest["archived"] = bool(archived)
            manifest["updated_at"] = _now_iso()
            self._write_manifest(artifact_id, manifest)
            return dict(manifest)

    def compare_versions(self, artifact_id: str, version_a: int, version_b: int) -> dict:
        """مقارنة إصدارين — ملخص سطور مضاف/محذوف، بلا ادعاء تشابه زائف."""
        import difflib

        content_a = self.get_artifact(artifact_id, version=int(version_a), include_content=True)["content"]
        content_b = self.get_artifact(artifact_id, version=int(version_b), include_content=True)["content"]
        lines_a = str(content_a or "").splitlines()
        lines_b = str(content_b or "").splitlines()
        diff = list(difflib.unified_diff(lines_a, lines_b, lineterm="", n=0))
        added = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
        removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
        return {
            "version_a": int(version_a), "version_b": int(version_b),
            "identical": content_a == content_b,
            "added_lines": added, "removed_lines": removed,
            "changed": added > 0 or removed > 0,
        }

    def export_artifact(self, artifact_id: str, target: str | Path, *,
                        version: int | None = None, overwrite: bool = False) -> dict:
        """تصدير إلى ملف حقيقي — لا كتابة فوق ملف موجود إلا بعلم صريح، ولا كتابة
        في مسارات النظام أو داخل مخزن المخرجات نفسه (حدود المسارات)."""
        manifest = self.get_artifact(artifact_id, version=version, include_content=True)
        target_path = Path(str(target or "")).expanduser()
        if not str(target_path).strip():
            raise ArtifactWorkspaceError("مسار التصدير مطلوب.")
        _ensure_safe_export_target(target_path, store_root=self.root)
        if target_path.exists() and not overwrite:
            raise ArtifactWorkspaceError(f"الملف موجود بالفعل: {target_path}. أعد المحاولة بعلم overwrite=true إن أردت الاستبدال.")
        content = str(manifest.get("content") or "")
        try:
            if target_path.parent and not target_path.parent.exists():
                target_path.parent.mkdir(parents=True, exist_ok=True)
            self._atomic_write(target_path, content.encode("utf-8"))
        except OSError as exc:
            raise ArtifactWorkspaceError(f"تعذر التصدير: {type(exc).__name__}") from exc
        return {
            "artifact_id": artifact_id, "version": manifest["selected_version"],
            "path": str(target_path), "bytes": len(content.encode("utf-8")),
        }


_SANITIZE_TAG_RE = re.compile(r"<\s*(script|iframe|object|embed|link|meta|base|form)\b[^>]*>.*?<\s*/\s*\1\s*>",
                              re.IGNORECASE | re.DOTALL)

# حدود المسارات (المرحلة 5): التصدير لا يلمس مسارات النظام ولا مخزن المخرجات.
_UNSAFE_EXPORT_PARTS = frozenset({
    "windows", "system32", "syswow64", "program files", "program files (x86)",
    "programdata", "appdata", "etc", "usr", "bin", "sbin", "var", "boot",
    "proc", "sys", "dev", "lib", "root",
})


def _ensure_safe_export_target(target: Path, *, store_root: Path | None = None) -> None:
    """يرفض مسارات النظام وجذر القرص والمخزن نفسه — حتى عبر روابط رمزية أو .."""
    try:
        resolved = target.expanduser().resolve()
    except (OSError, ValueError, RuntimeError):
        raise ArtifactWorkspaceError("مسار التصدير غير صالح.") from None
    anchor = str(resolved.anchor or "")
    if not anchor or str(resolved) in (anchor, anchor.rstrip("\\/")):
        raise ArtifactWorkspaceError("لا يمكن التصدير إلى جذر القرص؛ اختر مجلدًا محددًا.")
    parts = {str(part).lower() for part in resolved.parts}
    parts.update(part.lower() for part in re.split(r"[\\/]+", str(resolved)))
    if parts & _UNSAFE_EXPORT_PARTS:
        raise ArtifactWorkspaceError(
            "مسار التصدير داخل مجلد نظام محمي، وتم رفضه. اختر مجلدًا من مجلدات المستخدم (مثل سطح المكتب أو المستندات).")
    if has_reparse_component(target):
        raise ArtifactWorkspaceError("مسار التصدير يحتوي على نقطة إعادة توجيه.")
    if store_root is not None:
        try:
            store_resolved = Path(store_root).resolve()
            resolved.relative_to(store_resolved)
        except ValueError:
            pass
        else:
            raise ArtifactWorkspaceError(
                "لا يمكن التصدير داخل مخزن المخرجات نفسه حماية لسجلاته من الاختلاس.")
_SANITIZE_OPEN_TAG_RE = re.compile(r"<\s*(script|iframe|object|embed|link|meta|base|form)\b[^>]*/?\s*>",
                                   re.IGNORECASE)
_SANITIZE_EVENT_ATTR_RE = re.compile(r"\son[a-z]+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", re.IGNORECASE)
_SANITIZE_JS_URL_RE = re.compile(r"(href|src)\s*=\s*(\"|')?\s*(javascript|vbscript|data:text/html)[^\"'>\s]*",
                                 re.IGNORECASE)


def sanitize_preview(content: str, kind: str) -> str:
    """تعقيم HTML/SVG للمعاينة الآمنة — نص خام لأنواع أخرى.

    يشيل السكربتات والإطارات وأحداث on* وروابط javascript: — المحتوى غير الموثوق
    لا ينفذ أبدًا، والمعاينة عرض فقط.
    """
    text = str(content or "")
    if kind not in {"html", "svg"}:
        import html as _html

        return f"<pre>{_html.escape(text[:40000])}</pre>"
    text = text[:200000]
    text = _SANITIZE_TAG_RE.sub("", text)
    text = _SANITIZE_OPEN_TAG_RE.sub("", text)
    text = _SANITIZE_EVENT_ATTR_RE.sub("", text)
    text = _SANITIZE_JS_URL_RE.sub("", text)
    return text


__all__ = ["ArtifactWorkspaceError", "ArtifactWorkspaceStore", "ARTIFACT_TYPES", "MAX_DIFF_LINES"]
