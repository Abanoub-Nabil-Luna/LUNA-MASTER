# -*- coding: utf-8 -*-
"""فرق لقطات مزامنة الرفيق.

لقطة = قاموس معرف → (طابع، بصمة). الفرق ينتج: جديد، محذوف،
مُعدَّل (بصمة مختلفة بنفس المعرف). قرار محلي صرف يُستخدم
قبل بناء خطة مزامنة.
"""

from __future__ import annotations

from dataclasses import dataclass

_MAX_SNAPSHOT_ITEMS = 10_000


@dataclass(frozen=True)
class Snapshot:
    """لقطة: معرف → (طابع تعديل، بصمة محتوى)."""

    items: dict[str, tuple[float, str]]

    def validate(self) -> None:
        if len(self.items) > _MAX_SNAPSHOT_ITEMS:
            raise ValueError("لقطة تتجاوز الحد")
        for k, v in self.items.items():
            if not k:
                raise ValueError("معرف فارغ في اللقطة")
            if len(v) != 2 or v[0] < 0:
                raise ValueError("قيمة لقطة غير صالحة")


@dataclass(frozen=True)
class DiffResult:
    """نتيجة فرق: قوائم معرفات لكل فئة."""

    added: tuple[str, ...]
    removed: tuple[str, ...]
    modified: tuple[str, ...]

    def empty(self) -> bool:
        return not (self.added or self.removed or self.modified)


def diff(old: Snapshot, new: Snapshot) -> DiffResult:
    """فرق لقطتين: جديد/محذوف/مُعدل. الطابع لا يكفي — البصمة هي الفيصل."""
    old.validate()
    new.validate()
    old_keys = set(old.items)
    new_keys = set(new.items)
    added = tuple(sorted(new_keys - old_keys))
    removed = tuple(sorted(old_keys - new_keys))
    modified = tuple(sorted(
        k for k in (old_keys & new_keys)
        if old.items[k][1] != new.items[k][1]
    ))
    return DiffResult(added, removed, modified)


def change_summary(d: DiffResult) -> str:
    """ملخص نصي عربي للفرق."""
    if d.empty():
        return "لا تغييرات"
    parts = []
    if d.added:
        parts.append("جديد: %d" % len(d.added))
    if d.removed:
        parts.append("محذوف: %d" % len(d.removed))
    if d.modified:
        parts.append("مُعدل: %d" % len(d.modified))
    return "، ".join(parts)


def merge_snapshots(base: Snapshot, other: Snapshot) -> dict[str, tuple[float, str]]:
    """دمج لقطتين بأحدث طابع لكل معرف."""
    base.validate()
    other.validate()
    out = dict(base.items)
    for k, (ts, fp) in other.items.items():
        if k not in out or ts > out[k][0]:
            out[k] = (ts, fp)
    return out
