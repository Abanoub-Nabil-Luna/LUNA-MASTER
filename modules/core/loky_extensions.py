# -*- coding: utf-8 -*-
"""VEIO extension management: safe Agent Skills installs and MCP configuration.

Skills are declarative, untrusted guidance. MCP servers expose remote tools only
after explicit configuration and the existing central permission approval.
This module never imports or executes third-party Python packages.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote, unquote, urlparse

from loky_skills import SkillRegistry, SkillRegistryError
from loky_skill_security import scan_skill_directory


MAX_ARCHIVE_BYTES = 12 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 3000
MAX_SKILL_FILES = 120
MAX_SKILL_FILE_BYTES = 128 * 1024
MAX_SKILL_TOTAL_BYTES = 3 * 1024 * 1024
ALLOWED_TEXT_SUFFIXES = {
    ".md", ".markdown", ".txt", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
    ".py", ".js", ".mjs", ".cjs", ".ts", ".mts", ".cts", ".json", ".yaml",
    ".yml", ".toml", ".ini", ".cfg", ".html", ".htm", ".svg", ".xml",
}
SENSITIVE_FILENAMES = {".env", ".npmrc", ".netrc", ".pypirc"}
RESERVED_MCP_NAMES = {"github", "context7", "graphify", "figma", "windows_mcp"}
BLOCKED_HEADERS = {
    "host", "content-length", "content-type", "accept", "connection",
    "transfer-encoding", "mcp-session-id", "origin",
}
DEFAULT_CATALOGS = (
    {
        "name": "Anthropic Agent Skills",
        "kind": "skills",
        "url": "https://github.com/anthropics/skills",
        "license": "Apache-2.0 (تحقق من ترخيص كل حزمة)",
        "description": "مهارات معيارية بصيغة SKILL.md، وليست إضافات Python قابلة للتنفيذ.",
    },
    {
        "name": "MCP Servers Directory",
        "kind": "mcp",
        "url": "https://github.com/mcpHQ/awesome-mcp-servers",
        "license": "MIT للمستودع الفهرسي؛ تراخيص الخوادم تختلف",
        "description": "فهرس لاكتشاف خوادم MCP؛ يجب فحص كل خادم وترخيصه قبل ربطه.",
    },
    {
        "name": "OpenVoiceOS Skill Lifecycle",
        "kind": "reference",
        "url": "https://github.com/OpenVoiceOS/ovos-core",
        "license": "راجع ترخيص المصدر upstream",
        "description": "مرجع لدورة حياة المهارات والتحديث؛ لا نثبت runtime الخاص به داخل VEIO.",
    },
)


class ExtensionError(RuntimeError):
    """Safe, user-facing extension-management failure."""


@dataclass(frozen=True)
class SkillInstallPreview:
    source_url: str
    owner: str
    repository: str
    revision: str
    name: str
    description: str
    files: tuple[tuple[str, bytes], ...]
    skipped_files: tuple[str, ...]
    audit: dict[str, Any]


class ExtensionManager:
    """Manages user-installed skills and custom MCP server definitions.

    Third-party Python plugins are intentionally not supported in-process.
    """

    def __init__(
        self,
        skills_root: str | Path,
        skill_registry: SkillRegistry | None,
        integrations_path: str | Path,
        integration_hub=None,
        env=None,
        http_session=None,
    ):
        self.skills_root = Path(skills_root).expanduser()
        self.skill_registry = skill_registry
        self.integrations_path = Path(integrations_path).expanduser()
        self.integration_hub = integration_hub
        self.env = os.environ if env is None else env
        self.http_session = http_session

    @staticmethod
    def catalog_sources() -> list[dict[str, str]]:
        return [dict(item) for item in DEFAULT_CATALOGS]

    @staticmethod
    def _parse_github_source(source_url: str, branch: str | None = None) -> tuple[str, str, str | None, str | None]:
        raw = str(source_url or "").strip()
        parsed = urlparse(raw)
        try:
            parsed_port = parsed.port
        except ValueError:
            raise ExtensionError("منفذ رابط GitHub غير صالح.") from None
        if (
            parsed.scheme != "https"
            or parsed.hostname != "github.com"
            or parsed.username is not None
            or parsed.password is not None
            or parsed_port not in (None, 443)
            or parsed.query
            or parsed.fragment
        ):
            raise ExtensionError("مصدر الإضافة يجب أن يكون رابط HTTPS مباشرًا من github.com بلا بيانات دخول أو معاملات.")
        parts = [unquote(part) for part in parsed.path.strip("/").split("/") if part]
        if len(parts) < 2:
            raise ExtensionError("استخدم رابط مستودع GitHub أو رابط مجلد المهارة داخله.")
        owner, repository = parts[0], parts[1]
        if repository.endswith(".git"):
            repository = repository[:-4]
        slug = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
        if not slug.fullmatch(owner) or not slug.fullmatch(repository) or owner in {".", ".."} or repository in {".", ".."}:
            raise ExtensionError("اسم مالك المستودع أو المستودع غير صالح.")
        revision = str(branch or "").strip() or None
        skill_path = None
        if len(parts) > 2:
            if parts[2] not in {"tree", "blob"} or len(parts) < 4:
                raise ExtensionError("صيغة الرابط غير مدعومة. استخدم /tree/branch/path أو رابط المستودع.")
            if revision is not None and revision != parts[3]:
                raise ExtensionError("الفرع في الرابط لا يطابق الفرع المحدد.")
            revision = parts[3]
            tail = parts[4:]
            if parts[2] == "blob":
                if not tail or tail[-1].casefold() != "skill.md":
                    raise ExtensionError("رابط blob يجب أن يشير إلى ملف SKILL.md.")
                tail = tail[:-1]
            if any(part in {"", ".", ".."} or "\\" in part or "\x00" in part for part in tail):
                raise ExtensionError("مسار المهارة داخل المستودع غير صالح.")
            skill_path = "/".join(tail) or None
        if revision and (
            not re.fullmatch(r"[A-Za-z0-9._/-]{1,200}", revision)
            or revision.startswith("-")
            or any(part in {".", ".."} for part in revision.split("/"))
        ):
            raise ExtensionError("اسم الفرع أو الإصدار غير صالح.")
        return owner, repository, revision, skill_path

    def _session(self):
        if self.http_session is not None:
            return self.http_session
        try:
            import requests
        except ImportError:
            raise ExtensionError("تثبيت GitHub يحتاج requests، وهي من اعتماديات VEIO الأساسية.") from None
        self.http_session = requests.Session()
        return self.http_session

    def _default_branch(self, owner: str, repository: str) -> str:
        url = f"https://api.github.com/repos/{owner}/{repository}"
        try:
            response = self._session().get(
                url,
                headers={"Accept": "application/vnd.github+json", "User-Agent": "VEIO-Extensions"},
                timeout=(5, 15),
                allow_redirects=False,
            )
        except Exception as exc:
            raise ExtensionError(f"تعذر الوصول إلى بيانات GitHub ({type(exc).__name__}).") from None
        status = getattr(response, "status_code", 0)
        if status != 200:
            raise ExtensionError(f"تعذر قراءة المستودع من GitHub (HTTP {status}).")
        try:
            branch = response.json().get("default_branch", "")
        except Exception:
            branch = ""
        if not isinstance(branch, str) or not branch or len(branch) > 200:
            raise ExtensionError("لم يرجع GitHub اسم فرع افتراضي صالحًا.")
        return branch

    def _download_archive(self, owner: str, repository: str, revision: str) -> bytes:
        encoded_revision = quote(revision, safe="/")
        url = f"https://codeload.github.com/{owner}/{repository}/zip/refs/heads/{encoded_revision}"
        if revision.startswith("refs/tags/"):
            url = f"https://codeload.github.com/{owner}/{repository}/zip/{quote(revision, safe='/')}"
        try:
            response = self._session().get(
                url,
                headers={"User-Agent": "VEIO-Extensions", "Accept": "application/zip"},
                timeout=(5, 25),
                allow_redirects=False,
                stream=True,
            )
        except Exception as exc:
            raise ExtensionError(f"تعذر تنزيل أرشيف GitHub ({type(exc).__name__}).") from None
        final_url = str(getattr(response, "url", url) or url)
        final_host = (urlparse(final_url).hostname or "").lower()
        if final_host != "codeload.github.com":
            raise ExtensionError("تم رفض تحويل التنزيل إلى مضيف غير موثوق.")
        status = getattr(response, "status_code", 0)
        if status != 200:
            raise ExtensionError(f"تعذر تنزيل ملفات المستودع (HTTP {status}).")
        length = getattr(response, "headers", {}).get("Content-Length")
        try:
            if length and int(length) > MAX_ARCHIVE_BYTES:
                raise ExtensionError("أرشيف المستودع أكبر من الحد المسموح (12MB).")
        except (TypeError, ValueError):
            pass
        chunks = []
        total = 0
        iterator = getattr(response, "iter_content", None)
        try:
            stream = iterator(chunk_size=64 * 1024) if callable(iterator) else (getattr(response, "content", b""),)
            for chunk in stream:
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_ARCHIVE_BYTES:
                    raise ExtensionError("أرشيف المستودع تجاوز الحد المسموح (12MB).")
                chunks.append(bytes(chunk))
        except ExtensionError:
            raise
        except Exception as exc:
            raise ExtensionError(f"فشل قراءة أرشيف GitHub ({type(exc).__name__}).") from None
        payload = b"".join(chunks)
        if not payload:
            raise ExtensionError("أرشيف GitHub فارغ.")
        return payload

    @staticmethod
    def _safe_archive_path(raw_name: str) -> tuple[str, ...]:
        raw = str(raw_name or "")
        if "\\" in raw or "\x00" in raw:
            raise ExtensionError("الأرشيف يحتوي مسارًا غير آمن.")
        path = PurePosixPath(raw)
        parts = path.parts
        if path.is_absolute() or not parts or any(part in {"", ".", ".."} for part in parts):
            raise ExtensionError("الأرشيف يحتوي مسارًا خارج مجلد المستودع.")
        if len(parts) > 12:
            raise ExtensionError("الأرشيف يحتوي مسارًا عميقًا بصورة غير مسموحة.")
        reserved = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}
        for part in parts:
            if (
                part.endswith((".", " "))
                or any(char in '<>:"|?*' for char in part)
                or part.split(".", 1)[0].casefold() in reserved
            ):
                raise ExtensionError("الأرشيف يحتوي اسم ملف غير صالح على Windows.")
        return tuple(parts)

    @staticmethod
    def _read_manifest_metadata(content: bytes) -> tuple[str, str]:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeError:
            raise ExtensionError("ملف SKILL.md ليس نص UTF-8 صالحًا.") from None
        lines = text.splitlines()
        if not lines or lines[0].strip() != "---":
            raise ExtensionError("ملف SKILL.md لا يبدأ ببيانات Agent Skills القياسية.")
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end is None:
            raise ExtensionError("بيانات YAML في SKILL.md غير مكتملة.")
        try:
            import yaml
            metadata = yaml.safe_load("\n".join(lines[1:end]))
        except ImportError:
            raise ExtensionError("PyYAML مطلوب لقراءة وصف المهارة.") from None
        except Exception as exc:
            raise ExtensionError(f"بيانات المهارة غير صالحة ({type(exc).__name__}).") from None
        if not isinstance(metadata, dict):
            raise ExtensionError("بيانات المهارة يجب أن تكون حقول YAML.")
        name, description = metadata.get("name"), metadata.get("description")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
            raise ExtensionError("اسم المهارة غير مطابق لمعيار Agent Skills.")
        if not isinstance(description, str) or not description.strip() or len(description.strip()) > 1024:
            raise ExtensionError("وصف المهارة مفقود أو أطول من الحد المسموح.")
        return name, description.strip()

    def preview_skill_from_github(self, source_url: str, branch: str | None = None) -> SkillInstallPreview:
        """Download, validate and audit one selected GitHub skill without installing it."""
        owner, repository, revision, skill_path = self._parse_github_source(source_url, branch)
        if revision is None:
            revision = self._default_branch(owner, repository)
        archive_bytes = self._download_archive(owner, repository, revision)
        try:
            archive = zipfile.ZipFile(io.BytesIO(archive_bytes))
        except (zipfile.BadZipFile, OSError):
            raise ExtensionError("ملف GitHub الذي تم تنزيله ليس ZIP صالحًا.") from None

        try:
            infos = archive.infolist()
            if len(infos) > MAX_ARCHIVE_ENTRIES:
                raise ExtensionError("المستودع يحتوي عدد ملفات أكبر من حد الفحص.")
            root_names: set[str] = set()
            indexed: dict[str, zipfile.ZipInfo] = {}
            candidates = set()
            for info in infos:
                parts = self._safe_archive_path(info.filename.rstrip("/"))
                root_names.add(parts[0])
                mode = (info.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    raise ExtensionError("الأرشيف يحتوي رابطًا رمزيًا؛ تم رفض تثبيت المهارة.")
                if info.is_dir():
                    continue
                if info.flag_bits & 0x1:
                    raise ExtensionError("الأرشيف المشفر غير مدعوم.")
                relative_parts = parts[1:]
                if not relative_parts:
                    continue
                relative = PurePosixPath(*relative_parts).as_posix()
                if relative in indexed:
                    raise ExtensionError("الأرشيف يحتوي مسار ملف مكررًا.")
                indexed[relative] = info
                if PurePosixPath(relative).name.casefold() == "skill.md":
                    parent = str(PurePosixPath(relative).parent)
                    candidates.add("" if parent == "." else parent)
            if len(root_names) != 1:
                raise ExtensionError("بنية أرشيف GitHub غير متوقعة.")

            if skill_path is not None:
                candidate = skill_path.strip("/")
                if candidate not in candidates:
                    raise ExtensionError("لم يتم العثور على SKILL.md في المجلد المحدد.")
            else:
                unique = sorted(candidates)
                if len(unique) != 1:
                    raise ExtensionError(
                        "المستودع يحتوي أكثر من مهارة أو لا يحتوي مهارة واضحة؛ أرسل رابط مجلد المهارة المحدد (/tree/branch/path)."
                    )
                candidate = unique[0]

            prefix = candidate + "/" if candidate else ""
            selected: dict[str, bytes] = {}
            skipped: list[str] = []
            selected_total = 0
            for path, info in indexed.items():
                if not path.startswith(prefix):
                    continue
                relative = path[len(prefix):] if prefix else path
                if not relative or relative.count("/") > 3:
                    skipped.append(relative or path)
                    continue
                top = relative.split("/", 1)[0]
                if "/" in relative and top not in {"references", "assets", "scripts"}:
                    skipped.append(relative)
                    continue
                suffix = Path(relative).suffix.lower()
                if suffix not in ALLOWED_TEXT_SUFFIXES or Path(relative).name.lower() in SENSITIVE_FILENAMES:
                    skipped.append(relative)
                    continue
                if info.file_size < 0 or info.file_size > MAX_SKILL_FILE_BYTES:
                    raise ExtensionError("أحد ملفات المهارة أكبر من الحد المسموح (128KB).")
                selected_total += info.file_size
                if selected_total > MAX_SKILL_TOTAL_BYTES:
                    raise ExtensionError("إجمالي ملفات المهارة تجاوز الحد المسموح (3MB).")
                if info.file_size and info.compress_size == 0:
                    raise ExtensionError("الأرشيف يحتوي نسبة ضغط غير صالحة.")
                if info.compress_size and info.file_size > info.compress_size * 1000:
                    raise ExtensionError("الأرشيف يحتوي نسبة ضغط غير آمنة.")
                try:
                    data = archive.read(info)
                except Exception as exc:
                    raise ExtensionError(f"تعذر قراءة ملف من الأرشيف ({type(exc).__name__}).") from None
                if len(data) != info.file_size or b"\x00" in data[:4096]:
                    raise ExtensionError("أحد ملفات المهارة ليس ملف نص UTF-8 صالحًا.")
                try:
                    data.decode("utf-8")
                except UnicodeError:
                    skipped.append(relative)
                    continue
                selected[relative] = data
        finally:
            archive.close()

        manifest = selected.get("SKILL.md")
        if manifest is None:
            raise ExtensionError("المجلد المحدد لا يحتوي ملف SKILL.md بحروفه القياسية.")
        name, description = self._read_manifest_metadata(manifest)
        if candidate and PurePosixPath(candidate).name != name:
            raise ExtensionError("اسم مجلد المهارة في GitHub لا يطابق الاسم الموجود في SKILL.md.")
        if len(selected) > MAX_SKILL_FILES:
            raise ExtensionError("المهارة تحتوي ملفات أكثر من الحد المسموح.")

        with tempfile.TemporaryDirectory(prefix="veio-skill-preview-") as temp:
            candidate_dir = Path(temp) / name
            candidate_dir.mkdir()
            for relative, data in selected.items():
                target = candidate_dir.joinpath(*PurePosixPath(relative).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            try:
                SkillRegistry._parse_manifest(
                    candidate_dir / "SKILL.md", name, "user",
                    max_manifest_bytes=64 * 1024, max_body_chars=50_000,
                )
            except SkillRegistryError as exc:
                raise ExtensionError(f"ملف المهارة لا يطابق مواصفات VEIO: {exc}") from None
            audit = scan_skill_directory(candidate_dir)
        if audit.get("status") != "completed":
            raise ExtensionError("تعذر إكمال فحص أمان المهارة.")
        return SkillInstallPreview(
            source_url=str(source_url),
            owner=owner,
            repository=repository,
            revision=revision,
            name=name,
            description=description,
            files=tuple(sorted(selected.items())),
            skipped_files=tuple(sorted(skipped)),
            audit=audit,
        )

    def install_skill_preview(self, preview: SkillInstallPreview, allow_high_risk: bool = False) -> dict[str, Any]:
        """Install a reviewed preview atomically; scripts remain inert."""
        if not isinstance(preview, SkillInstallPreview):
            raise ExtensionError("معاينة المهارة غير صالحة أو منتهية.")
        risk = str(preview.audit.get("risk_level", "unknown"))
        if risk in {"critical", "unknown"}:
            raise ExtensionError("تم رفض المهارة بسبب مؤشرات حرجة أو نتيجة فحص غير معروفة.")
        if (risk == "high" or preview.audit.get("truncated")) and not allow_high_risk:
            raise ExtensionError("المهارة تحمل مؤشرات مرتفعة أو فحصًا غير مكتمل؛ يلزم تأكيد مراجعة إضافي.")
        if not preview.files or not any(name == "SKILL.md" for name, _ in preview.files):
            raise ExtensionError("المعاينة لا تحتوي ملف SKILL.md صالحًا.")

        if self.skill_registry is not None:
            existing = {item["name"]: item for item in self.skill_registry.list_skills()}
            current = existing.get(preview.name)
            if current and current.get("scope") != "user":
                raise ExtensionError("يوجد اسم مماثل لمهارة مدمجة أو موثوقة؛ لن نستبدلها.")
            if current:
                raise ExtensionError("المهارة مثبتة بالفعل. احذف نسخة المستخدم أولًا قبل تثبيت إصدار آخر.")

        root = self.skills_root
        if root.is_symlink():
            raise ExtensionError("مجلد مهارات المستخدم رابط رمزي؛ تم رفض التثبيت.")
        try:
            root.mkdir(parents=True, exist_ok=True)
            root = root.resolve(strict=True)
        except OSError as exc:
            raise ExtensionError(f"تعذر تجهيز مجلد المهارات ({type(exc).__name__}).") from None
        destination = root / preview.name
        if destination.exists() or destination.is_symlink():
            raise ExtensionError("مجلد المهارة موجود بالفعل.")
        temp_root = Path(tempfile.mkdtemp(prefix=".veio-extension-", dir=str(root)))
        staged = temp_root / preview.name
        try:
            staged.mkdir()
            for relative, data in preview.files:
                safe = PurePosixPath(relative)
                if safe.is_absolute() or any(part in {"", ".", ".."} for part in safe.parts):
                    raise ExtensionError("المعاينة تحتوي مسار ملف غير آمن.")
                target = staged.joinpath(*safe.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            metadata = {
                "manager": "VEIO Extension Manager",
                "source": preview.source_url,
                "repository": f"{preview.owner}/{preview.repository}",
                "revision": preview.revision,
                "installed_name": preview.name,
            }
            (staged / ".veio-extension.json").write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            SkillRegistry._parse_manifest(
                staged / "SKILL.md", preview.name, "user",
                max_manifest_bytes=64 * 1024, max_body_chars=50_000,
            )
            final_audit = scan_skill_directory(staged)
            if final_audit.get("risk_level") in {"critical", "unknown"}:
                raise ExtensionError("فشل فحص أمان الملفات بعد تجهيزها.")
            if final_audit.get("risk_level") == "high" and not allow_high_risk:
                raise ExtensionError("نتيجة الفحص بعد التجهيز تتطلب تأكيدًا إضافيًا.")
            os.replace(str(staged), str(destination))
        except ExtensionError:
            raise
        except Exception as exc:
            raise ExtensionError(f"فشل تثبيت المهارة ({type(exc).__name__}).") from None
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)

        if self.skill_registry is not None:
            self.skill_registry.refresh()
        return {
            "name": preview.name,
            "description": preview.description,
            "risk_level": final_audit.get("risk_level", "unknown"),
            "installed_path": str(destination),
            "source": preview.source_url,
            "files": len(preview.files),
            "skipped_files": len(preview.skipped_files),
        }

    def list_installed_skills(self) -> list[dict[str, Any]]:
        if self.skill_registry is None:
            return []
        self.skill_registry.refresh()
        rows = []
        for item in self.skill_registry.list_skills():
            row = dict(item)
            row["managed_by_veio"] = item.get("scope") == "user"
            if row["managed_by_veio"]:
                origin = self.skills_root / item["name"] / ".veio-extension.json"
                try:
                    data = json.loads(origin.read_text(encoding="utf-8"))
                    row["source"] = str(data.get("source", ""))[:300]
                except (OSError, ValueError):
                    row["source"] = ""
            rows.append(row)
        return rows

    def uninstall_skill(self, name: str) -> bool:
        key = str(name or "").strip()
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key):
            raise ExtensionError("اسم المهارة غير صالح.")
        root_raw = self.skills_root
        if root_raw.is_symlink():
            raise ExtensionError("مجلد مهارات المستخدم رابط رمزي؛ تم رفض الإزالة.")
        root = root_raw.resolve(strict=True)
        target = root / key
        if target.is_symlink() or not target.is_dir():
            raise ExtensionError("المهارة غير موجودة في مساحة المستخدم.")
        try:
            target.resolve(strict=True).relative_to(root)
        except (OSError, ValueError):
            raise ExtensionError("المسار خارج مجلد مهارات المستخدم.")
        if (target / "SKILL.md").is_symlink() or not (target / "SKILL.md").is_file():
            raise ExtensionError("لن تُحذف مجلدات لا تحمل بيان مهارة صالحًا.")
        if self.skill_registry is not None:
            row = next((x for x in self.skill_registry.list_skills() if x["name"] == key), None)
            if row and row.get("scope") != "user":
                raise ExtensionError("لا يمكن حذف مهارة مدمجة أو موثوقة من مدير إضافات المستخدم.")
        for path in target.rglob("*"):
            if path.is_symlink():
                raise ExtensionError("المهارة تحتوي رابطًا رمزيًا؛ تم رفض الإزالة الآمنة.")
        shutil.rmtree(target)
        if self.skill_registry is not None:
            self.skill_registry.refresh()
        return True

    def _read_integrations(self) -> dict[str, Any]:
        path = self.integrations_path
        if path.is_symlink():
            raise ExtensionError("ملف integrations.json رابط رمزي؛ تم رفض تعديله.")
        if not path.exists():
            return {}
        try:
            if not path.is_file() or path.stat().st_size > 512 * 1024:
                raise ExtensionError("ملف التكاملات ليس ملف JSON عاديًا أو تجاوز الحجم.")
            data = json.loads(path.read_text(encoding="utf-8"))
        except ExtensionError:
            raise
        except (OSError, ValueError):
            raise ExtensionError("ملف integrations.json غير صالح؛ لم يتم تغييره.") from None
        if not isinstance(data, dict):
            raise ExtensionError("الجذر في integrations.json يجب أن يكون كائن JSON.")
        return data

    def _write_integrations(self, data: dict[str, Any]) -> None:
        path = self.integrations_path
        if path.is_symlink():
            raise ExtensionError("ملف integrations.json رابط رمزي؛ تم رفض تعديله.")
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            fd, raw_temp = tempfile.mkstemp(prefix=".integrations-", suffix=".tmp", dir=str(path.parent))
            temp_path = Path(raw_temp)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(str(temp_path), str(path))
        except Exception as exc:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise ExtensionError(f"تعذر حفظ إعدادات التكاملات ({type(exc).__name__}).") from None

    @staticmethod
    def _validate_mcp_definition(name: str, label: str, url: str, key_env: str, key_header: str, key_prefix: str) -> dict[str, str]:
        name = str(name or "").strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", name) or name in RESERVED_MCP_NAMES:
            raise ExtensionError("اسم خادم MCP يجب أن يكون مميزًا وبحروف إنجليزية صغيرة، ولا يجوز أن يحجز اسمًا مدمجًا.")
        label = str(label or name).strip()
        if not label or len(label) > 120 or any(ord(ch) < 32 for ch in label):
            raise ExtensionError("اسم العرض مطلوب وبحد أقصى 120 حرفًا، ومن دون محارف تحكم.")
        raw_url = str(url or "")
        if urlparse(raw_url).query:
            raise ExtensionError("لا تضع مفاتيح أو معاملات سرية داخل عنوان MCP؛ استخدم متغير بيئة للمفتاح.")
        try:
            from luna_integrations import _validate_mcp_url
            safe_url = _validate_mcp_url(str(url or ""))
        except ImportError:
            parsed = urlparse(str(url or ""))
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
                raise ExtensionError("عنوان خادم MCP يجب أن يكون HTTPS صالحًا.") from None
            safe_url = str(url)
        except Exception as exc:
            raise ExtensionError(f"عنوان خادم MCP مرفوض ({type(exc).__name__}).") from None
        key_env = str(key_env or "").strip()
        if key_env and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", key_env):
            raise ExtensionError("اسم متغير البيئة للمفتاح غير صالح.")
        key_header = str(key_header or "Authorization").strip()
        if not re.fullmatch(r"[!#$%&'*+.^_|~0-9A-Za-z-]{1,128}", key_header):
            raise ExtensionError("اسم ترويسة المصادقة غير صالح.")
        if key_header.lower() in BLOCKED_HEADERS:
            raise ExtensionError("ترويسة المصادقة تتعارض مع ترويسات البروتوكول المحجوزة.")
        raw_prefix = str(key_prefix or "")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in raw_prefix):
            raise ExtensionError("بادئة المفتاح تحتوي محارف تحكم غير مسموحة.")
        key_prefix = raw_prefix[:80]
        return {
            "name": name, "label": label, "url": safe_url,
            "key_env": key_env, "key_header": key_header, "key_prefix": key_prefix,
        }

    def list_mcp_servers(self) -> list[dict[str, Any]]:
        data = self._read_integrations()
        servers = data.get("servers", [])
        if not isinstance(servers, list):
            return []
        rows = []
        for item in servers:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", ""))
            key_env = str(item.get("key_env", "") or "")
            rows.append({
                "name": name,
                "label": str(item.get("label", name)),
                "url": str(item.get("url", "")),
                "key_env": key_env,
                "key_header": str(item.get("key_header", "Authorization")),
                "configured": not key_env or bool(self.env.get(key_env)),
            })
        return rows

    def add_mcp_server(
        self,
        name: str,
        url: str,
        label: str = "",
        key_env: str = "",
        key_header: str = "Authorization",
        key_prefix: str = "Bearer ",
    ) -> dict[str, str]:
        record = self._validate_mcp_definition(name, label, url, key_env, key_header, key_prefix)
        data = self._read_integrations()
        servers = data.get("servers", [])
        if not isinstance(servers, list):
            raise ExtensionError("قائمة servers داخل integrations.json غير صالحة.")
        if any(isinstance(x, dict) and str(x.get("name", "")).lower() == record["name"] for x in servers):
            raise ExtensionError("يوجد خادم بهذا الاسم بالفعل؛ لم يتم استبدال أي إعداد.")
        servers.append(record)
        data["servers"] = servers
        self._write_integrations(data)
        self._reload_integration_hub()
        return {key: value for key, value in record.items() if key not in {"key_prefix"}}

    def remove_mcp_server(self, name: str) -> bool:
        key = str(name or "").strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", key) or key in RESERVED_MCP_NAMES:
            raise ExtensionError("اسم خادم MCP غير صالح أو محجوز.")
        data = self._read_integrations()
        servers = data.get("servers", [])
        if not isinstance(servers, list):
            raise ExtensionError("قائمة servers داخل integrations.json غير صالحة.")
        remaining = [x for x in servers if not (isinstance(x, dict) and str(x.get("name", "")).lower() == key)]
        if len(remaining) == len(servers):
            raise ExtensionError("خادم MCP غير موجود ضمن الإضافات المخصصة.")
        data["servers"] = remaining
        self._write_integrations(data)
        self._reload_integration_hub()
        return True

    def _reload_integration_hub(self) -> None:
        if self.integration_hub is not None:
            reload_method = getattr(self.integration_hub, "reload_custom_config", None)
            if callable(reload_method):
                reload_method()

    @staticmethod
    def format_audit(audit: dict[str, Any]) -> str:
        if not isinstance(audit, dict):
            return "تعذر فحص المهارة."
        levels = {
            "safe": "لا توجد مؤشرات واضحة",
            "low": "مؤشرات منخفضة",
            "medium": "مؤشرات متوسطة",
            "high": "مؤشرات مرتفعة",
            "critical": "مؤشرات حرجة",
            "unknown": "غير معروف",
        }
        lines = [
            f"مستوى الفحص: {levels.get(audit.get('risk_level'), 'غير معروف')}",
            f"الملفات التي فُحصت: {audit.get('scanned_files', 0)}",
            f"درجة المؤشرات: {audit.get('risk_score', 0)}/100",
        ]
        if audit.get("truncated"):
            lines.append("تحذير: الفحص لم يكتمل بسبب حدود الموارد.")
        for finding in (audit.get("findings") or [])[:12]:
            lines.append(
                f"- [{finding.get('severity')}] {finding.get('rule_id')} — "
                f"{finding.get('file', '')}: {finding.get('description', '')}"
            )
        lines.append("المهارة تظل تعليمات غير موثوقة؛ لا يتم تشغيل سكريبتاتها ولا منحها صلاحيات.")
        return "\n".join(lines)


__all__ = [
    "ExtensionError", "ExtensionManager", "SkillInstallPreview",
    "DEFAULT_CATALOGS",
]
