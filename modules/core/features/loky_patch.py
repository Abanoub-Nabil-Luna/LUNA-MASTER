"""Safe, project-scoped unified-diff application for LUNA.

Adapted from the reviewed OpenEidon apply-patch concept. Unlike the upstream tool,
this implementation requires a caller-provided project root and authorization
callback, rejects path escapes/symlinks/sensitive locations, validates every hunk
against the exact current file, keeps a backup, and writes atomically.
"""
from __future__ import annotations

import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable


class PatchError(ValueError):
    """Invalid, unsafe, or non-applicable project patch."""


HUNK_HEADER_RE = re.compile(
    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:.*)$"
)
ALLOWED_SUFFIXES = {
    ".py", ".json", ".md", ".txt", ".toml", ".ini", ".yaml", ".yml",
    ".html", ".css", ".js", ".bat",
}
DEFAULT_BLOCKED_NAMES = {
    ".env", "memory.json", "chat_history.json", "user_profile.json",
    "provider_selection.json", "attachment_memory.json",
}
DEFAULT_BLOCKED_DIRS = {
    ".git", "__pycache__", "node_modules", "venv", ".venv",
    "lok_data", "study_data", "self_improvement_data", "generated_media",
    "logs", ".loky_backups",
}
MAX_PATCH_CHARS = 64_000
MAX_PATCH_LINES = 2_000
MAX_FILE_BYTES = 300_000
MAX_HUNKS = 100
MAX_HUNK_LINES = 1_000


@dataclass(frozen=True)
class Hunk:
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: tuple[str, ...]


def _safe_header_path(value: str) -> str | None:
    value = value.strip().split("\t", 1)[0].strip()
    if value == "/dev/null":
        return None
    if value.startswith(("a/", "b/")):
        value = value[2:]
    return value.replace("\\", "/")


def parse_unified_patch(patch_text: str) -> tuple[str | None, list[Hunk]]:
    """Parse a single-file unified diff and validate hunk line counts."""
    if not isinstance(patch_text, str) or not patch_text.strip():
        raise PatchError("التعديل فارغ.")
    if len(patch_text) > MAX_PATCH_CHARS:
        raise PatchError("حجم التعديل أكبر من الحد المسموح (64KB).")
    raw_lines = patch_text.splitlines()
    if len(raw_lines) > MAX_PATCH_LINES:
        raise PatchError("عدد أسطر التعديل أكبر من الحد المسموح.")
    if any("\x00" in line for line in raw_lines):
        raise PatchError("التعديل يحتوي محرفًا غير صالح.")

    old_path: str | None = None
    new_path: str | None = None
    hunks: list[Hunk] = []
    body: list[str] | None = None
    current_header: tuple[int, int, int, int] | None = None
    old_seen = False
    new_seen = False

    def finish_hunk() -> None:
        nonlocal body, current_header
        if body is None or current_header is None:
            return
        old_start, old_count, new_start, new_count = current_header
        consumed_old = sum(1 for line in body if line.startswith((" ", "-")))
        produced_new = sum(1 for line in body if line.startswith((" ", "+")))
        if consumed_old != old_count or produced_new != new_count:
            raise PatchError(
                "أعداد أسطر hunk لا تطابق محتواه؛ أعد توليد unified diff."
            )
        if len(body) > MAX_HUNK_LINES:
            raise PatchError("Hunk واحد أطول من الحد المسموح.")
        hunks.append(Hunk(
            old_start, old_count, new_start, new_count, tuple(body)
        ))
        body = None
        current_header = None

    for line in raw_lines:
        if line.startswith("--- "):
            finish_hunk()
            if old_seen:
                raise PatchError("التعديل متعدد الملفات غير مسموح.")
            old_path = _safe_header_path(line[4:])
            old_seen = True
            continue
        if line.startswith("+++ "):
            finish_hunk()
            if not old_seen:
                raise PatchError("رأس الملف القديم مفقود.")
            if new_seen:
                raise PatchError("التعديل متعدد الملفات غير مسموح.")
            new_path = _safe_header_path(line[4:])
            new_seen = True
            continue

        match = HUNK_HEADER_RE.match(line)
        if match:
            finish_hunk()
            if not (old_seen and new_seen):
                raise PatchError("رأسا --- و+++ مطلوبان قبل hunk.")
            current_header = (
                int(match.group(1)),
                int(match.group(2)) if match.group(2) is not None else 1,
                int(match.group(3)),
                int(match.group(4)) if match.group(4) is not None else 1,
            )
            body = []
            continue

        if line == r"\ No newline at end of file":
            # Newline style/finality is preserved from the original target file.
            continue
        if current_header is not None:
            if not line or line[0] not in {" ", "+", "-"}:
                raise PatchError("سطر داخل hunk لا يبدأ بمسافة أو + أو -.")
            body.append(line)
            continue
        if line.strip() and not line.startswith(("diff ", "index ")):
            raise PatchError("تنسيق unified diff غير معروف.")

    finish_hunk()
    if not hunks:
        raise PatchError("لم يتم العثور على أي hunk صالح.")
    if len(hunks) > MAX_HUNKS:
        raise PatchError("عدد الأجزاء المعدلة أكبر من الحد المسموح.")
    if not (old_seen and new_seen):
        raise PatchError("رأسا الملف --- و+++ مطلوبان.")

    if old_path is None or new_path is None:
        raise PatchError("إنشاء الملفات وحذفها عبر patch غير مسموح.")
    if old_path != new_path:
        raise PatchError("لا يمكن تغيير اسم الملف داخل patch.")
    _validate_relative_path(old_path)
    return new_path, hunks


def _validate_relative_path(raw: str) -> tuple[str, ...]:
    normalized = str(raw or "").replace("\\", "/")
    if (
        not normalized
        or "\x00" in normalized
        or normalized.startswith("/")
        or re.match(r"^[A-Za-z]:", normalized)
    ):
        raise PatchError("المسار يجب أن يكون نسبيًا داخل مشروع LUNA.")
    parts = tuple(part for part in normalized.split("/") if part not in ("", "."))
    if not parts or any(part == ".." for part in parts):
        raise PatchError("المسار يحتوي انتقالًا خارج مجلد المشروع.")
    if any(part.lower() in DEFAULT_BLOCKED_DIRS for part in parts):
        raise PatchError("هذا المجلد محمي من تعديل الوكيل.")
    if parts[-1].lower() in DEFAULT_BLOCKED_NAMES:
        raise PatchError("هذا الملف محمي من تعديل الوكيل.")
    if Path(parts[-1]).suffix.lower() not in ALLOWED_SUFFIXES:
        raise PatchError("نوع الملف غير مسموح تعديله عبر patch.")
    return parts


def _match_hunk(
    hunk: Hunk,
    original_lines: list[str],
    position: int,
    index: int,
    already_applied: bool,
) -> tuple[list[str], int]:
    """Match one hunk at a position; return (replacement, consumed) or raise.

    In already_applied mode, a '-' block whose '+' replacement is already in
    the file is treated as satisfied (GNU-patch style noop detection) instead
    of context drift.
    """
    lines = hunk.lines
    replacement: list[str] = []
    cursor = position
    i = 0
    while i < len(lines):
        diff_line = lines[i]
        marker, text = diff_line[0], diff_line[1:]
        if marker in (" ", "-"):
            if cursor < len(original_lines) and original_lines[cursor] == text:
                if marker == " ":
                    replacement.append(original_lines[cursor])
                cursor += 1
                i += 1
                continue
            if already_applied and marker == "-" and cursor < len(original_lines):
                j = i
                while j < len(lines) and lines[j][0] == "-":
                    j += 1
                plus: list[str] = []
                while j < len(lines) and lines[j][0] == "+":
                    plus.append(lines[j][1:])
                    j += 1
                if plus and original_lines[cursor:cursor + len(plus)] == plus:
                    replacement.extend(
                        original_lines[cursor:cursor + len(plus)]
                    )
                    cursor += len(plus)
                    i = j
                    continue
            raise PatchError(
                f"Hunk {index}: اختلف سياق الملف عند السطر {cursor + 1}."
            )
        if marker == "+":
            replacement.append(text)
            i += 1
            continue
        raise PatchError(f"Hunk {index}: نوع سطر غير مدعوم.")
    expected = hunk.old_count if not already_applied else hunk.new_count
    if cursor - position != expected or len(replacement) != hunk.new_count:
        raise PatchError(f"Hunk {index}: أعداد أسطر غير متطابقة.")
    return replacement, cursor - position


def apply_hunks(original: str, hunks: list[Hunk]) -> str:
    """Apply hunks exactly at their declared positions, rejecting context drift."""
    if not isinstance(original, str):
        raise PatchError("محتوى الملف غير نصي.")
    newline = "\r\n" if "\r\n" in original else "\n"
    had_final_newline = original.endswith(("\n", "\r"))
    original_lines = original.splitlines()
    offset = 0
    previous_end = 0

    for index, hunk in enumerate(hunks, start=1):
        if hunk.old_start < 0 or hunk.new_start < 0:
            raise PatchError(f"Hunk {index}: رقم السطر غير صالح.")
        base = hunk.old_start - 1 if hunk.old_count else hunk.old_start
        position = base + offset
        if position < previous_end or position > len(original_lines):
            raise PatchError(f"Hunk {index}: موقع التعديل متداخل أو خارج الملف.")

        try:
            replacement, consumed = _match_hunk(
                hunk, original_lines, position, index, already_applied=False
            )
        except PatchError:
            # رقعة مطبقة مسبقًا ليست drift: أثبت ذلك ثم أعد الخطأ الأصلي.
            try:
                replacement, consumed = _match_hunk(
                    hunk, original_lines, position, index, already_applied=True
                )
            except PatchError:
                raise PatchError(
                    f"Hunk {index}: اختلف سياق الملف عند السطر {position + 1}."
                ) from None

        original_lines[position:position + consumed] = replacement
        offset += len(replacement) - consumed
        previous_end = position + len(replacement)

    result = newline.join(original_lines)
    if had_final_newline:
        result += newline
    return result


def apply_project_patch(
    project_root: str | Path,
    relative_path: str,
    patch_text: str,
    authorize: Callable[[], None],
    *,
    description: str = "apply_project_patch",
    max_file_bytes: int = MAX_FILE_BYTES,
) -> dict:
    """Validate, authorize, back up, and atomically update one project file."""
    root = Path(project_root).resolve()
    parts = _validate_relative_path(relative_path)
    candidate = root.joinpath(*parts)

    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise PatchError("روابط المجلدات والملفات الرمزية غير مسموحة.")

    target = candidate.resolve(strict=False)
    if target == root or root not in target.parents:
        raise PatchError("المسار النهائي خارج مشروع LUNA.")
    if not target.exists() or not target.is_file():
        raise PatchError("الملف الهدف يجب أن يكون موجودًا بالفعل.")
    if target.stat().st_size > max_file_bytes:
        raise PatchError("الملف أكبر من الحد المسموح لتطبيق patch.")
    try:
        # newline="" يحفظ نهايات الأسطر الأصلية (CRLF/LF) كما هي؛ الـpatch
        # يطابق المحتوى بعد تجريد النهايات ويعيد كتابتها بنفس أسلوب الملف.
        with target.open("r", encoding="utf-8", newline="") as stream:
            original = stream.read()
    except UnicodeDecodeError:
        raise PatchError("الملف الهدف ليس نصًا UTF-8.") from None

    header_path, hunks = parse_unified_patch(patch_text)
    if header_path is not None:
        header_parts = _validate_relative_path(header_path)
        if tuple(header_parts) != tuple(parts):
            raise PatchError("مسار رأس patch لا يطابق المسار المحدد.")
    patched = apply_hunks(original, hunks)
    if patched == original:
        return {"changed": False, "path": "/".join(parts), "hunks": len(hunks)}

    if not callable(authorize):
        raise PatchError("بوابة الموافقة غير متاحة؛ تم رفض التعديل.")
    authorize()

    backup_root = root / ".loky_backups"
    if backup_root.is_symlink():
        raise PatchError("مجلد النسخ الاحتياطية غير آمن.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    backup = backup_root / stamp / Path(*parts)
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target, backup)

    fd, temp_name = tempfile.mkstemp(
        prefix=target.name + ".loky_patch_",
        suffix=".tmp",
        dir=str(target.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(patched)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise

    return {
        "changed": True,
        "path": "/".join(parts),
        "hunks": len(hunks),
        "backup": str(backup.relative_to(root)),
        "bytes_written": len(patched.encode("utf-8")),
        "description": str(description)[:160],
    }


__all__ = [
    "PatchError", "Hunk", "parse_unified_patch", "apply_hunks", "apply_project_patch",
]
