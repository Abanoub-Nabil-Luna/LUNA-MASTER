"""Bounded, read-only OOXML package inspection adapted from LobsterAI's Office safety layer.

This module does not edit or execute documents. It validates the ZIP container before
python-docx/openpyxl/python-pptx reads it and classifies packages that should not be
rewritten because they contain macros, signatures, protection, review data, or external
content that the current LUNA editing helpers cannot preserve.
"""
from __future__ import annotations

import re
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any


MAX_COMPRESSED_BYTES = 30 * 1024 * 1024
MAX_MEMBERS = 10_000
MAX_EXPANDED_BYTES = 250 * 1024 * 1024
MAX_MEMBER_BYTES = 64 * 1024 * 1024
MAX_METADATA_XML_BYTES = 8 * 1024 * 1024
MAX_RELATIONSHIP_BYTES = 512 * 1024

_FORMATS = {
    ".docx": ("word", "word/document.xml", "wordprocessingml.document.main+xml"),
    ".docm": ("word", "word/document.xml", "ms-word.document.macroEnabled.main+xml"),
    ".xlsx": ("sheet", "xl/workbook.xml", "spreadsheetml.sheet.main+xml"),
    ".xlsm": ("sheet", "xl/workbook.xml", "ms-excel.sheet.macroEnabled.main+xml"),
    ".pptx": ("slides", "ppt/presentation.xml", "presentationml.presentation.main+xml"),
    ".pptm": ("slides", "ppt/presentation.xml", "ms-powerpoint.presentation.macroEnabled.main+xml"),
}

_REASON_LABELS = {
    "macros": "قد يحتوي الملف على وحدات ماكرو؛ القراءة فقط أكثر أمانًا من إعادة الحفظ.",
    "signature": "الملف يحتوي على توقيع رقمي قد يُبطل عند تعديل الحزمة.",
    "protection": "الملف يحتوي على حماية أو كلمة مرور للتعديل.",
    "tracked_changes": "مستند Word يحتوي على تغييرات متعقبة لا يديرها محرر LUNA الحالي.",
    "comments": "مستند Word يحتوي على تعليقات لا يديرها محرر LUNA الحالي.",
    "external_content": "الحزمة تحتوي على محتوى خارجي غير رابط تشعبي؛ لا يُعاد حفظها تلقائيًا.",
}


class OfficePackageInspectionError(ValueError):
    """The Office container is malformed, unsupported, or exceeds safe inspection limits."""


@dataclass(frozen=True)
class OfficePackageInspection:
    format: str
    extension: str
    size_bytes: int
    member_count: int
    expanded_size_bytes: int
    valid: bool
    editable_by_basic_tools: bool
    read_only_reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": self.format,
            "extension": self.extension,
            "size_bytes": self.size_bytes,
            "member_count": self.member_count,
            "expanded_size_bytes": self.expanded_size_bytes,
            "valid": self.valid,
            "editable_by_basic_tools": self.editable_by_basic_tools,
            "read_only_reasons": list(self.read_only_reasons),
            "warnings": [_REASON_LABELS.get(item, item) for item in self.read_only_reasons],
        }


def _safe_member_name(name: str) -> str:
    if not name or "\x00" in name or "\\" in name:
        raise OfficePackageInspectionError("Office archive contains an invalid member path.")
    member = PurePosixPath(name)
    raw_parts = name.split("/")
    if name.endswith("/"):
        raw_parts = raw_parts[:-1]
    if member.is_absolute() or any(part in {"", ".", ".."} for part in raw_parts):
        raise OfficePackageInspectionError("Office archive contains an unsafe member path.")
    if member.parts and (member.parts[0].endswith(":") or ":" in member.parts[0]):
        raise OfficePackageInspectionError("Office archive contains a drive-qualified member path.")
    return str(member)


def _xml_text(archive: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int) -> str:
    if info.file_size > limit:
        raise OfficePackageInspectionError("Office XML metadata part exceeds the inspection limit.")
    try:
        with archive.open(info, "r") as stream:
            data = stream.read(limit + 1)
    except (OSError, RuntimeError, zipfile.BadZipFile, NotImplementedError) as exc:
        raise OfficePackageInspectionError("Office package contains an unreadable XML part.") from exc
    if len(data) > limit:
        raise OfficePackageInspectionError("Office XML metadata part exceeds the inspection limit.")
    return data.decode("utf-8", errors="replace")


def _external_non_hyperlink_relationships(text: str) -> bool:
    for match in re.finditer(r"<(?:[A-Za-z0-9_]+:)?Relationship\b([^>]*)/?>", text, re.I):
        attrs = dict(
            (key.lower(), value)
            for key, quote, value in re.findall(
                r"([A-Za-z_:][\w:.-]*)\s*=\s*([\"'])(.*?)\2", match.group(1), re.S
            )
        )
        if attrs.get("targetmode", "").lower() == "external" and not attrs.get("type", "").lower().endswith("/hyperlink"):
            return True
    return False


def inspect_office_package(file_path: str | Path) -> OfficePackageInspection:
    """Inspect an OOXML file without executing macros or extracting package contents."""
    path = Path(file_path).expanduser().resolve()
    extension = path.suffix.lower()
    spec = _FORMATS.get(extension)
    if spec is None:
        raise OfficePackageInspectionError(f"Unsupported Office extension: {extension or '(none)'}")
    if not path.is_file():
        raise FileNotFoundError(str(path))
    size_bytes = path.stat().st_size
    if size_bytes <= 0 or size_bytes > MAX_COMPRESSED_BYTES:
        raise OfficePackageInspectionError("Office file is empty or exceeds the 30 MiB inspection limit.")

    family, required_part, expected_content_type = spec
    try:
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            if not infos or len(infos) > MAX_MEMBERS:
                raise OfficePackageInspectionError("Office package has an invalid or excessive member count.")

            by_name: dict[str, zipfile.ZipInfo] = {}
            expanded_size = 0
            for info in infos:
                normalized = _safe_member_name(info.filename)
                folded = normalized.casefold()
                if folded in by_name:
                    raise OfficePackageInspectionError("Office package contains duplicate member paths.")
                by_name[folded] = info
                if info.flag_bits & 0x1:
                    raise OfficePackageInspectionError("Encrypted Office ZIP members are not supported.")
                mode = (info.external_attr >> 16) & 0o170000
                if mode == stat.S_IFLNK:
                    raise OfficePackageInspectionError("Office package contains a symbolic link.")
                if info.file_size > MAX_MEMBER_BYTES:
                    raise OfficePackageInspectionError("Office package member exceeds the safe size limit.")
                expanded_size += info.file_size
                if expanded_size > MAX_EXPANDED_BYTES:
                    raise OfficePackageInspectionError("Office package exceeds the expanded-size limit.")
                if info.file_size > 1024 * 1024:
                    ratio = info.file_size / max(1, info.compress_size)
                    if ratio > 200:
                        raise OfficePackageInspectionError("Office package has a suspicious compression ratio.")

            content_info = by_name.get("[content_types].xml")
            root_info = by_name.get("_rels/.rels")
            required_info = by_name.get(required_part.casefold())
            if not content_info or not root_info or not required_info:
                raise OfficePackageInspectionError("File is not a complete Office Open XML package.")
            if root_info.file_size > MAX_RELATIONSHIP_BYTES:
                raise OfficePackageInspectionError("Office package root relationships exceed the safe limit.")
            content_types = _xml_text(archive, content_info, MAX_METADATA_XML_BYTES)
            if expected_content_type.lower() not in content_types.lower():
                raise OfficePackageInspectionError("Office package content type does not match its extension.")

            reasons: set[str] = set()
            names = [info.filename.casefold() for info in infos]
            if extension in {".docm", ".xlsm", ".pptm"} or any(name.endswith("vbaproject.bin") for name in names):
                reasons.add("macros")
            if any(name.startswith("_xmlsignatures/") for name in names):
                reasons.add("signature")

            xml_scanned = 0
            xml_budget = 0
            for info in infos:
                name = info.filename.casefold()
                if not name.endswith((".xml", ".rels")):
                    continue
                is_relationship = name.endswith(".rels")
                in_family = (
                    (family == "word" and name.startswith("word/"))
                    or (family == "sheet" and name.startswith(("xl/worksheets/", "xl/workbook.xml", "xl/_rels/", "xl/externallinks/")))
                    or (family == "slides" and name.startswith("ppt/"))
                )
                if not in_family and not is_relationship:
                    continue
                if info.file_size > MAX_METADATA_XML_BYTES:
                    continue
                xml_budget += info.file_size
                if xml_budget > 32 * 1024 * 1024 or xml_scanned >= 128:
                    break
                text = _xml_text(archive, info, MAX_METADATA_XML_BYTES)
                xml_scanned += 1
                if name.endswith(".rels") and _external_non_hyperlink_relationships(text):
                    reasons.add("external_content")
                if family == "word":
                    if re.search(r"<(?:[A-Za-z0-9_]+:)?(?:documentProtection)\b", text, re.I):
                        reasons.add("protection")
                    if re.search(r"<(?:[A-Za-z0-9_]+:)?(?:ins|del|moveFrom|moveTo)\b", text, re.I):
                        reasons.add("tracked_changes")
                    if re.search(r"<(?:[A-Za-z0-9_]+:)?(?:comment|commentRangeStart|commentRangeEnd|commentReference)\b", text, re.I):
                        reasons.add("comments")
                    if name.startswith("word/comments") and not re.search(r"<(?:[A-Za-z0-9_]+:)?comments\b[^>]*>\s*</", text, re.I):
                        reasons.add("comments")
                elif family == "sheet":
                    if re.search(r"<(?:[A-Za-z0-9_]+:)?(?:sheetProtection|workbookProtection)\b", text, re.I):
                        reasons.add("protection")
                elif family == "slides" and re.search(r"<(?:[A-Za-z0-9_]+:)?modifyVerifier\b", text, re.I):
                    reasons.add("protection")

            return OfficePackageInspection(
                format={"word": "Word", "sheet": "Excel", "slides": "PowerPoint"}[family],
                extension=extension,
                size_bytes=size_bytes,
                member_count=len(infos),
                expanded_size_bytes=expanded_size,
                valid=True,
                editable_by_basic_tools=not reasons,
                read_only_reasons=tuple(sorted(reasons)),
            )
    except OfficePackageInspectionError:
        raise
    except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise OfficePackageInspectionError("Office file is not a readable OOXML ZIP package.") from exc
