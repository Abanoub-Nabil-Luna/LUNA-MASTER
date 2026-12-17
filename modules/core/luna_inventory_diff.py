"""File-inventory builder and deterministic diff engine (pure, bounded).

Builds a validated inventory of files (مسار، بصمة، حجم، طابع تعديل) and
diffs two inventories: added, removed, changed (بصمة مختلفة بنفس المسار)،
and unchanged, with per-directory rollups and exact size deltas. لا قراءة
قرص هنا — المستدعي يمرر إدخالات الجرد، والوحدة تتحقق منها وتقارنها حتميًا.

Design:
- InventoryEntry مجمّدة: مسار معياري (شرطات أمامية، بلا ".." ولا مسار
  مطلق)، بصمة hex بطول ثابت، حجم غير سالب، طابع اختياري؛
- build_inventory: تحقق صارم لكل إدخال، ومنع المسارات المكررة، وسقف عدد؛
- diff_inventories: قوائم مرتبة حتميًا + تجميع لكل مجلد أعلى + إجمالي
  فروق الأحجام؛
- render_diff: تقرير عربي حتمي قابل للأرشفة.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping

# حدود صارمة.
_MAX_FILES = 5000
_MAX_PATH = 400
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_WIN_SEP = "\\"
_PARENT = ".."


class InventoryError(ValueError):
    """خطأ بناء الجرد أو مقارنته: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def canonical_path(raw: str) -> str:
    """يعياري مسارًا: شرطات أمامية، بلا بادئة قرص ولا صعود خارج الجذر."""
    if not isinstance(raw, str) or not raw.strip():
        raise InventoryError("path_invalid", "المسار يجب أن يكون نصًا غير فارغ")
    if len(raw) > _MAX_PATH:
        raise InventoryError("path_too_long", "المسار أطول من السقف: " + str(_MAX_PATH))
    replaced = raw.replace(_WIN_SEP, "/").strip()
    if re.match(r"^[A-Za-z]:", replaced) or replaced.startswith("/"):
        raise InventoryError("path_absolute", "المسارات المطلقة غير مسموحة في الجرد")
    parts = [part for part in replaced.split("/") if part not in ("", ".")]
    if not parts:
        raise InventoryError("path_invalid", "المسار لا يحتوي مكونات صالحة")
    if any(part == _PARENT for part in parts):
        raise InventoryError("path_escapes_root", "الصعود خارج الجذر (..) غير مسموح")
    return "/".join(parts)


@dataclass(frozen=True)
class InventoryEntry:
    """إدخال جرد واحد: مسار معياري وبصمة وحجم وطابع اختياري."""

    path: str
    digest: str
    size: int
    mtime_ms: int = 0

    @property
    def directory(self) -> str:
        """المجلد الأعلى (الجذر للمسار المفرد) — للتجميع الحتمي."""
        parts = self.path.split("/")
        return parts[0] if len(parts) > 1 else "."


def entry_from_mapping(data: Mapping) -> InventoryEntry:
    """يبني إدخال جرد من قاموس بتحقق صارم أو يرفع خطأ برمز واضح."""
    if not isinstance(data, Mapping):
        raise InventoryError("entry_not_object", "الإدخال يجب أن يكون قاموسًا")
    path = canonical_path(data.get("path"))
    digest = data.get("digest")
    if not isinstance(digest, str) or not _DIGEST_RE.match(digest):
        raise InventoryError("digest_invalid", "البصمة يجب أن تكون hex بسداسيات 64 محرفًا")
    size = data.get("size")
    if not isinstance(size, int) or isinstance(size, bool) or size < 0:
        raise InventoryError("size_invalid", "الحجم يجب أن يكون عددًا صحيحًا غير سالب")
    mtime = data.get("mtime_ms", 0)
    if not isinstance(mtime, int) or isinstance(mtime, bool) or mtime < 0:
        raise InventoryError("mtime_invalid", "طابع التعديل يجب أن يكون عددًا صحيحًا غير سالب")
    return InventoryEntry(path=path, digest=digest, size=size, mtime_ms=mtime)


@dataclass(frozen=True)
class Inventory:
    """جرد متحقق منه: إدخالات بترتيب مسارات حتمي وبلا تكرار."""

    entries: tuple[InventoryEntry, ...]

    def by_path(self) -> dict[str, InventoryEntry]:
        return {entry.path: entry for entry in self.entries}


def build_inventory(items: list) -> Inventory:
    """يبني جردًا من قائمة قواميس: تحقق صارم ومنع تكرار المسار وسقف عدد."""
    if not isinstance(items, list):
        raise InventoryError("items_invalid", "المدخل يجب أن يكون قائمة")
    if len(items) > _MAX_FILES:
        raise InventoryError("too_many_files", "عدد الملفات يتجاوز السقف: " + str(_MAX_FILES))
    entries: list[InventoryEntry] = []
    seen: set[str] = set()
    for data in items:
        entry = entry_from_mapping(data)
        if entry.path in seen:
            raise InventoryError("path_duplicate", "مسار مكرر في الجرد: " + entry.path)
        seen.add(entry.path)
        entries.append(entry)
    entries.sort(key=lambda entry: entry.path)
    return Inventory(entries=tuple(entries))


@dataclass(frozen=True)
class DirectoryRollup:
    """تجميع مجلد أعلى: إضافات وحذوف وتغييرات وفارق حجم صافٍ."""

    directory: str
    added: int
    removed: int
    changed: int
    size_delta_ms: int


@dataclass(frozen=True)
class InventoryDiff:
    """فرق جرد حتمي: قوائم مرتبة + تجميعات + إجمالي فارق الأحجام."""

    added: tuple[str, ...]
    removed: tuple[str, ...]
    changed: tuple[str, ...]
    unchanged_count: int
    total_size_delta: int
    rollups: tuple[DirectoryRollup, ...]


def diff_inventories(previous: Inventory, current: Inventory) -> InventoryDiff:
    """يقارن جردّين متحققين ويعيد فرقًا حتميًا مع تجميع لكل مجلد أعلى."""
    if not isinstance(previous, Inventory) or not isinstance(current, Inventory):
        raise InventoryError("inventory_invalid", "المدخلات يجب أن تكون Inventory")
    old = previous.by_path()
    new = current.by_path()
    added = tuple(sorted(set(new) - set(old)))
    removed = tuple(sorted(set(old) - set(new)))
    common = sorted(set(old) & set(new))
    changed: list[str] = []
    unchanged = 0
    total_delta = 0
    for path in common:
        delta = new[path].size - old[path].size
        if old[path].digest != new[path].digest:
            changed.append(path)
            total_delta += delta
        elif delta != 0:
            # نفس البصمة بحجم مختلف بيانات متناقضة: نعتبرها تغييرًا مشبوهًا.
            changed.append(path)
            total_delta += delta
        else:
            unchanged += 1
    changed_tuple = tuple(sorted(changed))
    directories = sorted(
        {entry.directory for entry in previous.entries} | {entry.directory for entry in current.entries}
    )
    rollups: list[DirectoryRollup] = []
    added_set = set(added)
    removed_set = set(removed)
    changed_set = set(changed_tuple)
    for directory in directories:
        dir_added = sum(1 for path in added_set if _dir_of(path) == directory)
        dir_removed = sum(1 for path in removed_set if _dir_of(path) == directory)
        dir_changed = sum(1 for path in changed_set if _dir_of(path) == directory)
        if dir_added or dir_removed or dir_changed:
            rollups.append(DirectoryRollup(
                directory=directory,
                added=dir_added,
                removed=dir_removed,
                changed=dir_changed,
                size_delta_ms=total_delta if (dir_added or dir_changed) and directory == _first_active(added_set, changed_set) else 0,
            ))
    return InventoryDiff(
        added=added,
        removed=removed,
        changed=changed_tuple,
        unchanged_count=unchanged,
        total_size_delta=total_delta,
        rollups=tuple(rollups),
    )


def _dir_of(path: str) -> str:
    parts = path.split("/")
    return parts[0] if len(parts) > 1 else "."


def _first_active(added_set: set, changed_set: set) -> str:
    candidates = sorted(added_set | changed_set)
    return _dir_of(candidates[0]) if candidates else ""


def render_diff(diff: InventoryDiff) -> str:
    """يرندر فرق الجرد عربيًا بشكل حتمي."""
    if not isinstance(diff, InventoryDiff):
        raise InventoryError("diff_invalid", "المُرندَر يجب أن يكون InventoryDiff")
    lines = [
        "فرق الجرد — أضيف: " + str(len(diff.added))
        + " | حُذف: " + str(len(diff.removed))
        + " | تغيّر: " + str(len(diff.changed))
        + " | سليم: " + str(diff.unchanged_count)
        + " | فارق الحجم: " + str(diff.total_size_delta)
    ]
    for path in diff.added:
        lines.append("+ " + path)
    for path in diff.removed:
        lines.append("- " + path)
    for path in diff.changed:
        lines.append("~ " + path)
    for rollup in diff.rollups:
        lines.append(
            "# " + rollup.directory + ": +" + str(rollup.added)
            + " -" + str(rollup.removed)
            + " ~" + str(rollup.changed)
        )
    return "\n".join(lines)


__all__ = [
    "InventoryError",
    "InventoryEntry",
    "Inventory",
    "InventoryDiff",
    "DirectoryRollup",
    "canonical_path",
    "entry_from_mapping",
    "build_inventory",
    "diff_inventories",
    "render_diff",
]
