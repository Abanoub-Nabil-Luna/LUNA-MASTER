# -*- coding: utf-8 -*-
"""مطبّق رقع JSON (S-ADJ) — مسارات dotted مع رفض صريح.

تحديث إعدادات عميقة يحتاج رقعًا آمنًا: مسار (a.b.0.c)، قيمة، عملية
(set/remove) مع منع الكتابة فوق نوع مختلف — هذا المطبّق ينفذ الرقعة
على قاموس مجمد المنبع (ينسخ قبل التعديل) حتميًا وبلا I/O.

العقد:
- المسار: مفاتيح نصية أو فهارس أعداد صحيحة مفصولة بنقطة — لا $ ولا أقواس.
- set: ينشئ المسارات الوسيطة كقواميس (أو قوائم عند فهرس رقمي) — لكن لا يكسر نوعًا قائمًا.
- remove: يرفض إزالة مفتاح غائب أو خارج نطاق قائمة (لا صمت).
- الأصل لا يُعدل أبدًا — كل عملية تنسخ المسار المتأثر فقط (نسخ عند الكتابة يدوي).
"""
from __future__ import annotations

from typing import Any, Mapping

__all__ = ["PatchError", "apply_patch", "set_path", "remove_path", "get_path"]


class PatchError(ValueError):
    """رقعة غير قابلة للتطبيق — رسائل عربية صريحة."""


def _split_path(path: str) -> "list":
    if not isinstance(path, str) or not path.strip():
        raise PatchError("المسار مطلوب نصًا غير فارغ")
    segments = [segment.strip() for segment in path.split(".")]
    if any(not segment for segment in segments):
        raise PatchError(f"مسار فيه مقطع فارغ: {path!r}")
    if any(segment.startswith("$") or "(" in segment for segment in segments):
        raise PatchError(f"صيغة مسار غير مدعومة: {path!r}")
    return segments


def get_path(document: Any, path: str) -> Any:
    """يقرأ قيمة مسار — الغائب يرفض صراحة."""
    segments = _split_path(path)
    current = document
    for depth, segment in enumerate(segments):
        if isinstance(current, Mapping):
            if segment not in current:
                raise PatchError(f"مفتاح غائب عند {'.'.join(segments[:depth + 1])}")
            current = current[segment]
        elif isinstance(current, list):
            if not segment.isdigit():
                raise PatchError(f"فهرس غير رقمي في قائمة عند {'.'.join(segments[:depth])}")
            index = int(segment)
            if index >= len(current):
                raise PatchError(f"فهرس خارج النطاق عند {'.'.join(segments[:depth + 1])}")
            current = current[index]
        else:
            raise PatchError(f"المسار ينزل داخل نوع بسيط عند {'.'.join(segments[:depth + 1])}")
    return current


def _set_nested(current: Any, segments: "list", depth: int, value: Any) -> Any:
    segment = segments[depth]
    last = depth == len(segments) - 1
    if isinstance(current, Mapping):
        clone = dict(current)
        if last:
            existing = clone.get(segment)
            if existing is not None and not isinstance(value, type(existing)) and not (
                isinstance(existing, (int, float)) and isinstance(value, (int, float))
            ):
                raise PatchError(
                    f"القيمة الجديدة نوعها مختلف عن الموجود عند {segment}: "
                    f"{type(existing).__name__} → {type(value).__name__}")
            clone[segment] = value
        else:
            clone[segment] = _set_nested(clone.get(segment, {}), segments, depth + 1, value)
        return clone
    if isinstance(current, list):
        if not segment.isdigit():
            raise PatchError(f"فهرس غير رقمي في قائمة عند {segment}")
        index = int(segment)
        if last:
            if index >= len(current):
                raise PatchError(f"فهرس خارج النطاق عند {segment}")
            clone = list(current)
            clone[index] = value
            return clone
        if index >= len(current):
            raise PatchError(f"فهرس خارج النطاق عند {segment}")
        clone = list(current)
        clone[index] = _set_nested(current[index], segments, depth + 1, value)
        return clone
    if current is None and not last:
        # إنشاء مسار وسيط
        return {} if not segments[depth + 1].isdigit() else []
    if last:
        return value
    raise PatchError(f"لا يمكن النزول داخل نوع بسيط عند {segment}")


def set_path(document: Any, path: str, value: Any) -> Any:
    """يعيد وثيقة جديدة بقيمة مضبوطة — الأصل سليم."""
    segments = _split_path(path)
    return _set_nested(document, segments, 0, value)


def remove_path(document: Any, path: str) -> Any:
    """يعيد وثيقة جديدة بلا المفتاح — الغائب يرفض."""
    segments = _split_path(path)
    if len(segments) < 1:
        raise PatchError("مسار فارغ")
    parent = get_path(document, ".".join(segments[:-1])) if len(segments) > 1 else document
    leaf = segments[-1]
    if isinstance(parent, Mapping):
        if leaf not in parent:
            raise PatchError(f"مفتاح غائب للإزالة: {path!r}")
        clone = dict(parent) if len(segments) == 1 else None
        if len(segments) == 1:
            clone.pop(leaf)
            return clone
        # نسخ السلسلة الأبوية حتى الورقة
        return _remove_nested(document, segments, 0)
    if isinstance(parent, list):
        if not leaf.isdigit() or int(leaf) >= len(parent):
            raise PatchError(f"فهرس غير صالح للإزالة: {path!r}")
        return _remove_nested(document, segments, 0)
    raise PatchError(f"الأب ليس حاوية عند {path!r}")


def _remove_nested(current: Any, segments: "list", depth: int) -> Any:
    segment = segments[depth]
    if depth == len(segments) - 1:
        if isinstance(current, Mapping):
            clone = dict(current)
            clone.pop(segment)
            return clone
        clone = list(current)
        clone.pop(int(segment))
        return clone
    if isinstance(current, Mapping):
        clone = dict(current)
        clone[segment] = _remove_nested(current[segment], segments, depth + 1)
        return clone
    clone = list(current)
    clone[int(segment)] = _remove_nested(current[int(segment)], segments, depth + 1)
    return clone


def apply_patch(document: Any, operations: "list") -> Any:
    """يطبق سلسلة عمليات بالترتيب: {op, path, value?} — أي فشل يوقف الكل."""
    if not isinstance(operations, (list, tuple)):
        raise PatchError("العمليات ليست قائمة")
    result = document
    for index, operation in enumerate(operations):
        if not isinstance(operation, Mapping):
            raise PatchError(f"عملية {index} ليست خريطة")
        op = str(operation.get("op", "")).strip()
        path = str(operation.get("path", "")).strip()
        if op == "set":
            if "value" not in operation:
                raise PatchError(f"عملية {index}: set بلا قيمة")
            result = set_path(result, path, operation["value"])
        elif op == "remove":
            result = remove_path(result, path)
        else:
            raise PatchError(f"عملية {index}: نوع غير مدعوم: {op!r}")
    return result
