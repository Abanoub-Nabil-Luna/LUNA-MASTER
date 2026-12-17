# -*- coding: utf-8 -*-
"""لقطات حالة الجلسة (S-ADJ) — تجميد حالة قابل للمقارنة حتميًا.

الجلسات الطويلة تحتاج لقطات للمقارنة (ما تغيّر بين لحظتين)؛ هذه
الوحدة تبني لقطة من قاموس حالة، تحسب تجزئة ثابتة للقطة (مرتبة
المفاتيح)، وتنتج مقارنة (diff) بين لقطتين بقوائم مضافة/محذوفة/مغيرة.

العقد:
- اللقطة: قاموس مسطح (قيم نصية/عددية/بولية فقط) — العمق مرفوض صراحة.
- التجزئة: sha256 للتمثيل المرتب — ثابتة عبر التشغيلات.
- المقارنة: added/removed/changed بقوائم مفروزة — بلا صمت.
- القيم بأنواع غير مسموحة ⇒ خطأ صريح (لا تحويل).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Mapping

__all__ = ["SnapshotError", "StateSnapshot", "make_snapshot", "compare_snapshots"]

_ALLOWED = (str, int, float, bool)


class SnapshotError(ValueError):
    """لقطة غير صالحة — رسائل عربية صريحة."""


@dataclass(frozen=True)
class StateSnapshot:
    """لقطة مجمدة: القيم + التجزئة."""

    values: Mapping
    digest: str

    def to_dict(self) -> dict:
        return {"values": dict(self.values), "digest": self.digest}


def _validate_values(values: Mapping) -> dict:
    if not isinstance(values, Mapping):
        raise SnapshotError("القيم ليست خريطة")
    cleaned: dict = {}
    for key, value in values.items():
        key_text = str(key).strip()
        if not key_text:
            raise SnapshotError("مفتاح فارغ في اللقطة")
        if not isinstance(value, _ALLOWED):
            raise SnapshotError(f"قيمة غير مسموحة للمفتاح {key_text}: {type(value).__name__}")
        if isinstance(value, float) and value != value:
            raise SnapshotError(f"قيمة NaN للمفتاح {key_text}")
        cleaned[key_text] = value
    if not cleaned:
        raise SnapshotError("لقطة فارغة لا تُجمَّد")
    return cleaned


def make_snapshot(values: Mapping) -> StateSnapshot:
    """يبني لقطة مجمدة بتجزئة ثابتة."""
    cleaned = _validate_values(values)
    canonical = json.dumps(cleaned, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return StateSnapshot(values=dict(sorted(cleaned.items())), digest=digest)


def compare_snapshots(before: StateSnapshot, after: StateSnapshot) -> dict:
    """يقارن لقطتين — القوائم مفروزة والفراغات المفتاحية مشتركة فقط."""
    if not isinstance(before, StateSnapshot) or not isinstance(after, StateSnapshot):
        raise SnapshotError("المدخلات ليست لقطتين")
    old_keys = set(before.values)
    new_keys = set(after.values)
    added = sorted(new_keys - old_keys)
    removed = sorted(old_keys - new_keys)
    changed = sorted(
        key for key in (old_keys & new_keys)
        if before.values[key] != after.values[key]
    )
    return {"added": added, "removed": removed, "changed": changed,
            "same": before.digest == after.digest}
