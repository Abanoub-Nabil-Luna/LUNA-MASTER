"""Prepare disposable, network-isolated Windows Sandbox workspaces for VEIO.

This module only creates a sanitized snapshot and a .wsb configuration. It never
launches Windows Sandbox or executes commands. The mapped input snapshot is
read-only; the only writable host mapping is a dedicated output directory.
Networking, clipboard, vGPU, audio/video input, and printer redirection are
disabled in the generated configuration.
"""
from __future__ import annotations

import os
import shutil
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


class WindowsSandboxError(ValueError):
    """The requested workspace cannot be prepared safely."""


class LunaWindowsSandbox:
    MAX_FILES = 10_000
    MAX_TOTAL_BYTES = 512 * 1024 * 1024
    MAX_FILE_BYTES = 64 * 1024 * 1024
    MAX_CONFIG_BYTES = 64 * 1024

    IGNORED_DIRS = {
        ".git", ".hg", ".svn", ".venv", "venv", "env", "node_modules",
        "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
        "backups", "build", "dist", "target", ".idea", ".vscode",
        "generated_media", ".loky_backups", "state", "lok_data",
        "study_data", "self_improvement_data", "logs", "agent_logs",
        "automations", "memory", "chat_history",
    }
    SENSITIVE_NAMES = {
        ".env", ".env.local", ".env.production", ".netrc", ".pypirc",
        "credentials.json", "secrets.json", "token.json",
        "google_calendar_token.json", "id_rsa", "id_ed25519",
        "authorized_keys", "subagent_tasks.json", "reminders.json",
        "integrations.json", "provider_selection.json", "memory.json",
    }
    SENSITIVE_SUFFIXES = {
        ".pem", ".key", ".p12", ".pfx", ".ppk", ".kdbx",
    }

    def __init__(
        self,
        project_root: str | Path,
        state_root: str | Path | None = None,
        *,
        windows: bool | None = None,
        sandbox_executable: str | Path | None = None,
        home: str | Path | None = None,
    ):
        self.project_root = Path(project_root).expanduser().resolve()
        self.state_root = Path(
            state_root or (self.project_root / "data" / "state" / "windows_sandbox")
        ).expanduser().resolve()
        self.windows = (os.name == "nt") if windows is None else bool(windows)
        self.home = Path(home or Path.home()).expanduser().resolve()
        discovered = shutil.which("WindowsSandbox.exe") if self.windows else None
        self.sandbox_executable = (
            Path(sandbox_executable).expanduser()
            if sandbox_executable is not None
            else (Path(discovered) if discovered else None)
        )

    def status(self) -> dict[str, Any]:
        available = bool(
            self.windows
            and self.sandbox_executable
            and self.sandbox_executable.is_file()
        )
        return {
            "platform_supported": self.windows,
            "sandbox_executable_found": bool(
                self.sandbox_executable and self.sandbox_executable.is_file()
            ),
            "available": available,
            "executable": str(self.sandbox_executable) if self.sandbox_executable else "",
            "note": (
                "Preparing a workspace does not launch it. Windows Sandbox requires a supported Windows edition, "
                "virtualization enabled in firmware, and the optional Windows feature."
            ),
        }

    def _allowed_roots(self) -> tuple[Path, ...]:
        candidates = (
            self.project_root,
            self.home / "Desktop",
            self.home / "Documents",
            self.home / "Downloads",
        )
        return tuple(
            root.resolve(strict=False)
            for root in candidates
            if root.exists() and root.is_dir() and not root.is_symlink()
        )

    def _resolve_workspace(self, value: str | Path) -> Path:
        raw = str(value or "").strip()
        if not raw or len(raw) > 1024:
            raise WindowsSandboxError("حدد مجلد مشروع صالحًا.")
        candidate = Path(raw).expanduser()
        if candidate.is_symlink():
            raise WindowsSandboxError("روابط المجلدات الرمزية غير مسموح بها.")
        try:
            root = candidate.resolve(strict=True)
        except (OSError, RuntimeError):
            raise WindowsSandboxError("مجلد المشروع غير موجود أو يتعذر الوصول إليه.") from None
        if not root.is_dir():
            raise WindowsSandboxError("المسار المحدد ليس مجلدًا.")
        if not any(root.is_relative_to(allowed) for allowed in self._allowed_roots()):
            raise WindowsSandboxError(
                "للحماية، تجهيز Sandbox مسموح فقط داخل مجلد المشروع أو Desktop/Documents/Downloads."
            )
        return root

    @classmethod
    def _is_sensitive_file(cls, path: Path) -> bool:
        name = path.name.casefold()
        return (
            name in cls.SENSITIVE_NAMES
            or name.startswith(".env.")
            or "secret" in name
            or "credential" in name
            or path.suffix.casefold() in cls.SENSITIVE_SUFFIXES
        )

    def _copy_workspace(self, source: Path, destination: Path) -> dict[str, int]:
        destination.mkdir(parents=True, exist_ok=False)
        copied_files = 0
        copied_bytes = 0
        skipped_files = 0

        for current, dirs, files in os.walk(source, topdown=True, followlinks=False):
            current_path = Path(current)
            safe_dirs = []
            for name in dirs:
                item = current_path / name
                if name.casefold() in self.IGNORED_DIRS or item.is_symlink():
                    continue
                safe_dirs.append(name)
            dirs[:] = safe_dirs

            for name in sorted(files, key=str.casefold):
                src = current_path / name
                if src.is_symlink() or self._is_sensitive_file(src):
                    skipped_files += 1
                    continue
                try:
                    stat = src.stat()
                except OSError:
                    skipped_files += 1
                    continue
                if not src.is_file() or stat.st_size > self.MAX_FILE_BYTES:
                    skipped_files += 1
                    continue
                if copied_files >= self.MAX_FILES:
                    raise WindowsSandboxError(
                        f"عدد الملفات تجاوز الحد ({self.MAX_FILES}). اختر مجلدًا أصغر."
                    )
                if copied_bytes + stat.st_size > self.MAX_TOTAL_BYTES:
                    raise WindowsSandboxError(
                        "إجمالي حجم المشروع تجاوز 512 ميجابايت؛ اختر مجلدًا أصغر."
                    )

                relative = src.relative_to(source)
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                # Recheck immediately before copying; never intentionally copy a
                # symlink and never follow a directory symlink during traversal.
                if src.is_symlink():
                    skipped_files += 1
                    continue
                try:
                    shutil.copy2(src, target, follow_symlinks=False)
                except (OSError, shutil.Error):
                    try:
                        target.unlink(missing_ok=True)
                    except OSError:
                        pass
                    skipped_files += 1
                    continue
                copied_files += 1
                copied_bytes += stat.st_size

        if copied_files == 0:
            raise WindowsSandboxError("لم يتم العثور على ملفات آمنة لنسخها داخل مساحة الاختبار.")
        return {
            "files_copied": copied_files,
            "bytes_copied": copied_bytes,
            "files_skipped": skipped_files,
        }

    @staticmethod
    def _append_text(parent: ET.Element, name: str, value: str) -> ET.Element:
        item = ET.SubElement(parent, name)
        item.text = value
        return item

    def _write_wsb(self, session_root: Path, input_dir: Path, output_dir: Path) -> Path:
        root = ET.Element("Configuration")
        self._append_text(root, "VGpu", "Disable")
        self._append_text(root, "Networking", "Disable")
        self._append_text(root, "ClipboardRedirection", "Disable")
        self._append_text(root, "AudioInput", "Disable")
        self._append_text(root, "VideoInput", "Disable")
        self._append_text(root, "PrinterRedirection", "Disable")
        self._append_text(root, "ProtectedClient", "Enable")
        self._append_text(root, "MemoryInMB", "4096")

        mapped = ET.SubElement(root, "MappedFolders")
        input_mapping = ET.SubElement(mapped, "MappedFolder")
        self._append_text(input_mapping, "HostFolder", str(input_dir))
        self._append_text(input_mapping, "SandboxFolder", "C:\\VEIO\\Input")
        self._append_text(input_mapping, "ReadOnly", "true")

        output_mapping = ET.SubElement(mapped, "MappedFolder")
        self._append_text(output_mapping, "HostFolder", str(output_dir))
        self._append_text(output_mapping, "SandboxFolder", "C:\\VEIO\\Output")
        self._append_text(output_mapping, "ReadOnly", "false")

        xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        if len(xml_bytes) > self.MAX_CONFIG_BYTES:
            raise WindowsSandboxError("ملف إعداد Sandbox تجاوز الحجم المسموح.")
        path = session_root / "VEIO-ReadOnly-Workspace.wsb"
        path.write_bytes(xml_bytes)
        return path

    def prepare(self, workspace: str | Path) -> dict[str, Any]:
        if not self.windows:
            raise WindowsSandboxError("Windows Sandbox متاح على Windows Pro/Enterprise/Education فقط.")
        status = self.status()
        if not status["available"]:
            raise WindowsSandboxError(
                "لم يتم العثور على WindowsSandbox.exe. تأكد من إصدار Windows المدعوم وتفعيل ميزة Windows Sandbox والافتراضية."
            )

        source = self._resolve_workspace(workspace)
        self.state_root.mkdir(parents=True, exist_ok=True)
        session_id = uuid.uuid4().hex
        session_root = self.state_root / session_id
        input_dir = session_root / "input"
        output_dir = session_root / "output"
        try:
            session_root.mkdir(parents=True, exist_ok=False)
            copy_report = self._copy_workspace(source, input_dir)
            output_dir.mkdir(parents=True, exist_ok=False)
            config = self._write_wsb(session_root, input_dir, output_dir)
            manifest = {
                "session_id": session_id,
                "source": str(source),
                "input_snapshot": str(input_dir),
                "output_folder": str(output_dir),
                "config": str(config),
                **copy_report,
                "networking": "disabled",
                "clipboard": "disabled",
                "gpu": "disabled",
                "input_mapping": "read-only",
                "output_mapping": "dedicated-writable-output-folder",
                "launched": False,
            }
            return manifest
        except Exception:
            shutil.rmtree(session_root, ignore_errors=True)
            raise
