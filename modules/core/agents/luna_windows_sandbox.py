"""Prepare and open disposable, network-isolated Windows Sandbox workspaces for VEIO.

VEIO snapshots a sanitized workspace, validates its .wsb configuration again
before launch, and opens only that generated configuration through the Windows
file association. It does not inject commands or run arbitrary host processes
inside the guest. Input is read-only; the only writable host mapping is a
dedicated output directory.
"""
from __future__ import annotations

import json
import hashlib
import os
import re
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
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
    # حدود تنفيذ الأوامر داخل الضيف: أمر واحد بسطر واحد، وجلسة قصيرة العمر.
    MAX_COMMAND_CHARS = 1_000
    SESSION_MAX_AGE_HOURS = 12
    TASK_SCRIPT_NAME = "veio_task.cmd"
    GUEST_INPUT_DIR = r"C:\VEIO\Input"
    GUEST_OUTPUT_DIR = r"C:\VEIO\Output"
    GUEST_RESULT_NAME = "run_result.txt"
    MAX_RESULT_FILES = 20
    MAX_RESULT_FILE_BYTES = 256 * 1024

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

    def _write_wsb(self, session_root: Path, input_dir: Path, output_dir: Path,
                   logon_command: str | None = None) -> Path:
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
        self._append_text(input_mapping, "SandboxFolder", self.GUEST_INPUT_DIR)
        self._append_text(input_mapping, "ReadOnly", "true")

        output_mapping = ET.SubElement(mapped, "MappedFolder")
        self._append_text(output_mapping, "HostFolder", str(output_dir))
        self._append_text(output_mapping, "SandboxFolder", self.GUEST_OUTPUT_DIR)
        self._append_text(output_mapping, "ReadOnly", "false")

        if logon_command is not None:
            # الأمر الخام لا يدخل XML أبدًا — يعيش داخل ملف الدفعة في المدخلات فقط،
            # وLogonCommand يستدعي المسار الثابت لحاله؛ فلا مسار لحقن الإعداد.
            logon = ET.SubElement(root, "LogonCommand")
            self._append_text(logon, "Command", logon_command)

        xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        if len(xml_bytes) > self.MAX_CONFIG_BYTES:
            raise WindowsSandboxError("ملف إعداد Sandbox تجاوز الحجم المسموح.")
        path = session_root / "VEIO-ReadOnly-Workspace.wsb"
        path.write_bytes(xml_bytes)
        return path

    @staticmethod
    def _safe_session_id(value: Any) -> str:
        session_id = str(value or "").strip().lower()
        if not re.fullmatch(r"[0-9a-f]{32}", session_id):
            raise WindowsSandboxError("معرّف جلسة Sandbox غير صالح.")
        return session_id

    @staticmethod
    def _write_manifest(session_root: Path, manifest: dict[str, Any]) -> None:
        target = session_root / "manifest.json"
        if target.is_symlink():
            raise WindowsSandboxError("ملف سجل Sandbox رابط رمزي؛ تم رفض الحفظ.")
        temp_path = None
        try:
            fd, raw_path = tempfile.mkstemp(
                prefix=".manifest-", suffix=".tmp", dir=str(session_root)
            )
            temp_path = Path(raw_path)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(manifest, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(str(temp_path), str(target))
        except Exception:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise WindowsSandboxError("تعذر حفظ سجل جلسة Sandbox بأمان.") from None

    def get_session(self, session_id: str) -> dict[str, Any]:
        """Read one previously prepared VEIO Sandbox session from local metadata."""
        safe_id = self._safe_session_id(session_id)
        if self.state_root.is_symlink():
            raise WindowsSandboxError("مجلد حالة Sandbox رابط رمزي؛ تم رفض الوصول.")
        root = self.state_root / safe_id
        if root.is_symlink() or not root.is_dir():
            raise WindowsSandboxError("جلسة Sandbox غير موجودة.")
        manifest_path = root / "manifest.json"
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise WindowsSandboxError("بيانات جلسة Sandbox غير موجودة أو غير صالحة.")
        try:
            if manifest_path.stat().st_size > 64 * 1024:
                raise WindowsSandboxError("سجل Sandbox أكبر من الحد المسموح.")
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except WindowsSandboxError:
            raise
        except (OSError, ValueError, UnicodeError, TypeError):
            raise WindowsSandboxError("تعذر قراءة سجل جلسة Sandbox.") from None
        if not isinstance(data, dict) or data.get("session_id") != safe_id:
            raise WindowsSandboxError("هوية جلسة Sandbox لا تطابق مجلدها.")
        return data

    def _validate_prepared_config(
        self, session_id: str, manifest: dict[str, Any]
    ) -> tuple[Path, Path, Path]:
        safe_id = self._safe_session_id(session_id)
        if self.state_root.is_symlink() or not self.state_root.is_dir():
            raise WindowsSandboxError("مجلد حالة Sandbox غير موجود أو رابط رمزي.")
        raw_session_root = self.state_root / safe_id
        if raw_session_root.is_symlink() or not raw_session_root.is_dir():
            raise WindowsSandboxError("جلسة Sandbox غير موجودة أو رابط رمزي.")
        session_root = raw_session_root.resolve(strict=True)
        state_root = self.state_root.resolve(strict=True)
        if session_root.parent != state_root:
            raise WindowsSandboxError("مسار جلسة Sandbox خرج عن مجلد الحالة المخصص.")
        input_dir = session_root / "input"
        output_dir = session_root / "output"
        config_path = session_root / "VEIO-ReadOnly-Workspace.wsb"
        for candidate in (input_dir, output_dir, config_path):
            if candidate.is_symlink():
                raise WindowsSandboxError("أحد ملفات جلسة Sandbox رابط رمزي؛ تم رفض التشغيل.")
        if not input_dir.is_dir() or not output_dir.is_dir() or not config_path.is_file():
            raise WindowsSandboxError("ملفات جلسة Sandbox غير مكتملة.")
        try:
            recorded_paths = (
                manifest.get("input_snapshot"),
                manifest.get("output_folder"),
                manifest.get("config"),
            )
            if any(not isinstance(value, str) or not value.strip() for value in recorded_paths):
                raise ValueError("missing manifest path")
            resolved_recorded = tuple(Path(value).resolve(strict=True) for value in recorded_paths)
            resolved_expected = (
                input_dir.resolve(strict=True),
                output_dir.resolve(strict=True),
                config_path.resolve(strict=True),
            )
        except (OSError, RuntimeError, TypeError, ValueError):
            raise WindowsSandboxError("مسارات جلسة Sandbox المحفوظة غير موجودة أو غير صالحة.") from None
        if resolved_recorded[0] != resolved_expected[0]:
            raise WindowsSandboxError("مسار مدخلات Sandbox لا يطابق سجل الجلسة.")
        if resolved_recorded[1] != resolved_expected[1]:
            raise WindowsSandboxError("مسار المخرجات لا يطابق سجل الجلسة.")
        if resolved_recorded[2] != resolved_expected[2]:
            raise WindowsSandboxError("ملف الإعداد لا يطابق سجل الجلسة.")
        if config_path.stat().st_size > self.MAX_CONFIG_BYTES:
            raise WindowsSandboxError("ملف إعداد Sandbox أكبر من الحد المسموح.")
        try:
            root = ET.parse(config_path).getroot()
        except (ET.ParseError, OSError):
            raise WindowsSandboxError("ملف إعداد Sandbox ليس XML صالحًا.") from None
        allowed_top_level = {
            "VGpu", "Networking", "ClipboardRedirection", "AudioInput",
            "VideoInput", "PrinterRedirection", "ProtectedClient",
            "MemoryInMB", "MappedFolders",
        }
        staged_command = manifest.get("staged_command")
        if staged_command:
            allowed_top_level.add("LogonCommand")
        child_tags = [child.tag for child in root]
        if (
            root.tag != "Configuration"
            or root.attrib
            or len(child_tags) != len(set(child_tags))
            or set(child_tags) != allowed_top_level
        ):
            raise WindowsSandboxError("ملف إعداد Sandbox يحتوي على عناصر غير معتمدة أو مكررة أو ناقصة.")
        settings = {child.tag: child for child in root}
        required_disabled = ("VGpu", "Networking", "ClipboardRedirection",
                             "AudioInput", "VideoInput", "PrinterRedirection")
        if any(settings.get(key) is None or (settings[key].text or "").strip() != "Disable"
               for key in required_disabled):
            raise WindowsSandboxError("إعداد Sandbox لا يضمن تعطيل الاتصالات والأجهزة المشتركة.")
        if settings.get("ProtectedClient") is None or settings["ProtectedClient"].text != "Enable":
            raise WindowsSandboxError("ProtectedClient غير مفعّل في إعداد Sandbox.")
        if settings.get("MemoryInMB") is None or (settings["MemoryInMB"].text or "").strip() != "4096":
            raise WindowsSandboxError("حد الذاكرة في إعداد Sandbox تغيّر عن قيمة VEIO المسموحة.")
        mappings = settings.get("MappedFolders")
        rows = mappings.findall("MappedFolder") if mappings is not None else []
        if mappings is None or mappings.attrib or len(mappings) != 2 or len(rows) != 2:
            raise WindowsSandboxError("عدد المجلدات المربوطة لا يطابق إعداد VEIO الآمن.")
        expected = (
            (str(input_dir), self.GUEST_INPUT_DIR, "true"),
            (str(output_dir), self.GUEST_OUTPUT_DIR, "false"),
        )
        for row, (host, guest, read_only) in zip(rows, expected):
            row_tags = [child.tag for child in row]
            if (
                row.attrib
                or len(row_tags) != 3
                or len(set(row_tags)) != 3
                or set(row_tags) != {"HostFolder", "SandboxFolder", "ReadOnly"}
            ):
                raise WindowsSandboxError("إحدى وصلات المجلدات تحتوي على إعدادات غير معتمدة.")
            actual_host = row.findtext("HostFolder", "")
            actual_guest = row.findtext("SandboxFolder", "")
            actual_read_only = row.findtext("ReadOnly", "").lower()
            if (
                Path(actual_host).resolve(strict=True) != Path(host).resolve(strict=True)
                or actual_guest.casefold() != guest.casefold()
                or actual_read_only != read_only
            ):
                raise WindowsSandboxError("إعداد المجلدات المربوطة تغيّر؛ تم رفض تشغيل Sandbox.")
        if staged_command:
            expected_logon = self._expected_logon_command()
            actual_logon = settings.get("LogonCommand")
            if actual_logon is None or actual_logon.findtext("Command", "") != expected_logon:
                raise WindowsSandboxError(
                    "أمر تسجيل الدخول داخل Sandbox لا يطابق المهمة المجهزة؛ تم رفض التشغيل.")
            script_path = input_dir / self.TASK_SCRIPT_NAME
            if script_path.is_symlink() or not script_path.is_file():
                raise WindowsSandboxError("ملف مهمة Sandbox مفقود أو رابط رمزي.")
            if script_path.stat().st_size > 32 * 1024:
                raise WindowsSandboxError("ملف مهمة Sandbox تجاوز الحد المسموح.")
            digest = hashlib.sha256(script_path.read_bytes()).hexdigest()
            if digest != manifest.get("staged_script_sha256"):
                raise WindowsSandboxError(
                    "ملف مهمة Sandbox تغيّر بعد التجهيز؛ تم رفض التشغيل.")
        return session_root, config_path, output_dir

    def launch(self, session_id: str) -> dict[str, Any]:
        """Open a VEIO-generated .wsb file through Windows file association."""
        if not self.windows:
            raise WindowsSandboxError("تشغيل Windows Sandbox متاح على Windows فقط.")
        status = self.status()
        if not status["available"]:
            raise WindowsSandboxError(
                "WindowsSandbox.exe غير متاح. تحقق من إصدار Windows وميزة Windows Sandbox والافتراضية."
            )
        safe_id = self._safe_session_id(session_id)
        manifest = self.get_session(safe_id)
        created_at = str(manifest.get("created_at") or "")
        if created_at:
            try:
                age_hours = (
                    datetime.now(timezone.utc)
                    - datetime.fromisoformat(created_at)
                ).total_seconds() / 3600
            except ValueError:
                raise WindowsSandboxError("تاريخ تجهيز جلسة Sandbox غير صالح.") from None
            if age_hours > self.SESSION_MAX_AGE_HOURS:
                raise WindowsSandboxError(
                    f"انتهت صلاحية جلسة Sandbox (أكثر من {self.SESSION_MAX_AGE_HOURS} ساعة)."
                    " جهّز جلسة جديدة قبل التشغيل.")
        session_root, config_path, output_dir = self._validate_prepared_config(safe_id, manifest)
        if bool(manifest.get("launch_requested")):
            raise WindowsSandboxError(
                "تم طلب تشغيل جلسة Sandbox هذه بالفعل. جهّز جلسة جديدة قبل إعادة التشغيل."
            )
        start_file = getattr(os, "startfile", None)
        if not callable(start_file):
            raise WindowsSandboxError("فتح ملفات .wsb عبر Windows Shell غير متاح في هذه العملية.")
        try:
            # Microsoft documents opening a .wsb file via its Windows file association.
            start_file(str(config_path))
        except OSError as exc:
            raise WindowsSandboxError(
                f"تعذر فتح ملف Windows Sandbox ({type(exc).__name__})."
            ) from None

        manifest["launch_requested"] = True
        manifest["launch_requested_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        manifest["launched"] = False  # Shell acceptance is not proof that the guest desktop is ready.
        try:
            self._write_manifest(session_root, manifest)
        except WindowsSandboxError:
            return {
                "session_id": safe_id,
                "launch_requested": True,
                "output_folder": str(output_dir),
                "manifest_saved": False,
                "note": "تم طلب فتح Windows Sandbox لكن تعذر حفظ سجل طلب التشغيل.",
            }
        return {
            "session_id": safe_id,
            "launch_requested": True,
            "output_folder": str(output_dir),
            "note": "تم طلب فتح Windows Sandbox؛ هذا لا يؤكد أن سطح المكتب الافتراضي أصبح جاهزًا.",
        }

    @classmethod
    def _validate_command(cls, command: str) -> str:
        """أمر ضيف واحد بسطر واحد ومقيد الطول — بلا أصفار ولا أسطر إضافية.

        الضيف نفسه قابل للاستهلاك ومعزول الشبكة؛ الهدف هنا منع حقن ملف الدفعة
        أو إعداد XML، وليس مراجعة نوايا المستخدم.
        """
        text = str(command or "").strip()
        if not text:
            raise WindowsSandboxError("الأمر فارغ.")
        if len(text) > cls.MAX_COMMAND_CHARS:
            raise WindowsSandboxError(f"الأمر أطول من الحد المسموح ({cls.MAX_COMMAND_CHARS} حرفًا).")
        if "\n" in text or "\r" in text or "\x00" in text:
            raise WindowsSandboxError("أوامر متعددة الأسطر غير مسموحة؛ أمر واحد فقط لكل جلسة.")
        return text

    @classmethod
    def _expected_logon_command(cls) -> str:
        return (
            f'cmd /c "{cls.GUEST_INPUT_DIR}\\{cls.TASK_SCRIPT_NAME}"'
        )

    @classmethod
    def _task_script_body(cls, command: str) -> str:
        safe = cls._validate_command(command)
        result_path = f"{cls.GUEST_OUTPUT_DIR}\\{cls.GUEST_RESULT_NAME}"
        return (
            "@echo off\r\n"
            "rem VEIO disposable guest task; the guest VM is destroyed on close.\r\n"
            f"cmd /c {safe} > \"{result_path}\" 2>&1\r\n"
            "exit /b %errorlevel%\r\n"
        )

    def stage_command(self, session_id: str, command: str) -> dict[str, Any]:
        """يكتب أمر مهمة واحد داخل نسخة المدخلات قبل التشغيل، ويسجله في السجل."""
        safe_id = self._safe_session_id(session_id)
        manifest = self.get_session(safe_id)
        if bool(manifest.get("launch_requested")):
            raise WindowsSandboxError("لا يمكن تجهيز مهمة لجلسة Sandbox طُلد تشغيلها بالفعل.")
        body = self._task_script_body(command)
        input_dir = self.state_root / safe_id / "input"
        if input_dir.is_symlink() or not input_dir.is_dir():
            raise WindowsSandboxError("مجلد مدخلات الجلسة غير موجود.")
        script_path = input_dir / self.TASK_SCRIPT_NAME
        if script_path.is_symlink():
            raise WindowsSandboxError("مسار ملف المهمة رابط رمزي؛ تم رفض الكتابة.")
        script_path.write_bytes(body.encode("utf-8"))
        manifest["staged_command"] = self._validate_command(command)
        manifest["staged_script"] = str(script_path)
        manifest["staged_script_sha256"] = hashlib.sha256(script_path.read_bytes()).hexdigest()
        manifest["staged_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        manifest["guest_output_expected"] = f"{self.GUEST_OUTPUT_DIR}\\{self.GUEST_RESULT_NAME}"
        session_root = self.state_root / safe_id
        self._write_manifest(session_root, manifest)
        return {
            "session_id": safe_id,
            "script": str(script_path),
            "guest_output_expected": manifest["guest_output_expected"],
        }

    def collect_result(self, session_id: str) -> dict[str, Any]:
        """يجمع مخرجات مهمة الضيف من مجلد الإخراج المخصص — بقراءة محدودة الحدود."""
        safe_id = self._safe_session_id(session_id)
        manifest = self.get_session(safe_id)
        output_dir = self.state_root / safe_id / "output"
        if output_dir.is_symlink() or not output_dir.is_dir():
            raise WindowsSandboxError("مجلد إخراج الجلسة غير موجود.")
        files: list[dict[str, Any]] = []
        for candidate in sorted(output_dir.iterdir(), key=lambda p: p.name):
            if len(files) >= self.MAX_RESULT_FILES:
                break
            if candidate.is_symlink() or not candidate.is_file():
                continue
            if candidate.stat().st_size > self.MAX_RESULT_FILE_BYTES:
                files.append({"name": candidate.name, "size": candidate.stat().st_size,
                              "content": "", "truncated": True})
                continue
            try:
                content = candidate.read_text(encoding="utf-8", errors="replace")
            except (OSError, UnicodeError):
                continue
            files.append({"name": candidate.name, "size": len(content),
                          "content": content, "truncated": False})
        return {
            "session_id": safe_id,
            "launch_requested": bool(manifest.get("launch_requested")),
            "staged_command": manifest.get("staged_command", ""),
            "files": files,
            "note": "النتائج تظهر فقط بعد أن ينتهي الضيف من كتابتها في مجلد الإخراج.",
        }

    def prepare(self, workspace: str | Path, command: str | None = None) -> dict[str, Any]:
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
                "launch_requested": False,
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            self._write_manifest(session_root, manifest)
            if command is not None:
                self.stage_command(session_id, command)
                # إعادة توليد الإعداد بعد التجهيز حتى يحمل LogonCommand المطابق للسجل.
                config = self._write_wsb(session_root, input_dir, output_dir,
                                         logon_command=self._expected_logon_command())
                manifest = self.get_session(session_id)
            return manifest
        except Exception:
            shutil.rmtree(session_root, ignore_errors=True)
            raise


class SandboxShellRunner:
    """مسار تنفيذ shell للوكيل داخل Windows Sandbox فقط — بلا رجوع للمضيف.

    مفعّل صراحةً عبر LUNA_COMPUTER_SANDBOX=1. عندما يكون مطلوبًا وغير متاح،
    يرفض بدل التنفيذ على المضيف؛ العزل الذي لا يُطبَّق ليس خيارًا ثالثًا.
    كل طلب يمر أولًا بالبوابة المركزية في ComputerAgent قبل الوصول إلى هنا.
    """

    def __init__(self, sandbox: LunaWindowsSandbox, workspace: str | Path | None = None,
                 enabled: bool | None = None):
        self.sandbox = sandbox
        default_workspace = sandbox.project_root / "data" / "state" / "windows_sandbox_shell"
        self.workspace = Path(workspace or default_workspace).expanduser().resolve()
        if enabled is None:
            enabled = os.getenv("LUNA_COMPUTER_SANDBOX", "").strip().lower() in {"1", "true", "yes"}
        self.enabled = bool(enabled)

    def submit(self, command: str) -> dict[str, Any]:
        if not self.enabled:
            raise WindowsSandboxError(
                "تنفيذ الساندبوكس غير مفعّل: اضبط LUNA_COMPUTER_SANDBOX=1 أولًا.")
        if not self.sandbox.status()["available"]:
            raise WindowsSandboxError(
                "وضع الساندبوكس الإلزامي مفعّل لكن WindowsSandbox.exe غير متاح؛"
                " تم رفض التنفيذ بدل تشغيله على المضيف.")
        manifest = self.sandbox.prepare(self.workspace, command=command)
        launched = self.sandbox.launch(manifest["session_id"])
        return {
            "mode": "windows-sandbox",
            "session_id": manifest["session_id"],
            "output_folder": manifest["output_folder"],
            "guest_output_expected": manifest.get("guest_output_expected", ""),
            "launch_requested": launched.get("launch_requested", False),
            "note": "الأمر يعمل داخل الضيف المعزول؛ اجمع النتيجة عبر result(session_id).",
        }

    def result(self, session_id: str) -> dict[str, Any]:
        return self.sandbox.collect_result(session_id)

    def run(self, command: str) -> str:
        """واجهة ComputerAgent: إرسال الأمر للضيف — التنفيذ في الضيف غير متزامن."""
        import json as _json

        return _json.dumps(self.submit(command), ensure_ascii=False)
