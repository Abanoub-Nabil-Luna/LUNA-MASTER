"""JSON-shaped structure validator: depth, size, keys, strings (pure).

Validates any already-parsed JSON-like structure before it enters LUNA
internals: عمق محدود، عدد عقد محدود، مفاتيح بنمط صارم، نصوص بسقف، وأنواع
مسموحة فقط (قاموس/قائمة/نص/عدد/منطقي/None). الفحص يعيد قائمة مشاكل بمسارات
دقيقة بدل استثناء غامض — والحتمية كاملة.

Design:
- validate_structure(root): مشاكل بمسارات نقاطية (depth_exceeded:المسار…)؛
- StructureLimits مجمّدة: عمق، عقد، نص، مفاتيح لكل قاموس؛
- النصوص بتحكم: سقف طول + رفض محارف التحكم اختياريًا؛
- None مسموح كقيمة صريحة (null) وليس غيابًا.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# حدود صارمة.
_MAX_DEPTH_LIMIT = 24
_MAX_NODES_LIMIT = 100_000
_MAX_STRING_LIMIT = 100_000
_MAX_KEYS_LIMIT = 1_000
_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]{0,63}$")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


class StructureError(ValueError):
    """خطأ استخدام المدقق: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class StructureLimits:
    """حدود فحص البنية: كلها سقوف علوية صارمة."""

    max_depth: int = 8
    max_nodes: int = 10_000
    max_string: int = 10_000
    max_keys_per_dict: int = 100
    reject_control_chars: bool = True

    def __post_init__(self) -> None:
        checks = (
            ("max_depth", self.max_depth, 1, _MAX_DEPTH_LIMIT),
            ("max_nodes", self.max_nodes, 1, _MAX_NODES_LIMIT),
            ("max_string", self.max_string, 1, _MAX_STRING_LIMIT),
            ("max_keys_per_dict", self.max_keys_per_dict, 1, _MAX_KEYS_LIMIT),
        )
        for name, value, low, high in checks:
            if not isinstance(value, int) or isinstance(value, bool) or value < low or value > high:
                raise StructureError(name + "_invalid", name + " عدد صحيح بين " + str(low) + " و " + str(high))
        if not isinstance(self.reject_control_chars, bool):
            raise StructureError("reject_flag_invalid", "رفض محارف التحكم منطقي")


def _walk(node: object, path: str, depth: int, limits: StructureLimits, state: dict) -> None:
    if state["nodes"] >= limits.max_nodes:
        state["issues"].append("too_many_nodes:" + path)
        return
    state["nodes"] += 1
    if depth > limits.max_depth:
        state["issues"].append("depth_exceeded:" + path or "depth_exceeded:root")
        return
    if node is None or isinstance(node, (bool, int, float)):
        return
    if isinstance(node, str):
        if len(node) > limits.max_string:
            state["issues"].append("string_too_long:" + path)
        if limits.reject_control_chars and _CONTROL_RE.search(node):
            state["issues"].append("control_chars:" + path)
        return
    if isinstance(node, dict):
        keys = list(node.keys())
        if len(keys) > limits.max_keys_per_dict:
            state["issues"].append("too_many_keys:" + path)
        for key in keys:
            if not isinstance(key, str) or not _KEY_RE.match(key):
                state["issues"].append("key_invalid:" + path + "." + str(key))
                continue
            _walk(node[key], path + "." + key if path else key, depth + 1, limits, state)
        return
    if isinstance(node, list):
        for index, item in enumerate(node):
            _walk(item, path + "[" + str(index) + "]", depth + 1, limits, state)
        return
    state["issues"].append("unsupported_type:" + path + ":" + type(node).__name__)


def validate_structure(root: object, limits: StructureLimits | None = None) -> tuple[str, ...]:
    """يفحص بنية JSON-like ويعيد أكواد مشاكل بمساراتها (فارغ = سليمة)."""
    limits = limits or StructureLimits()
    if not isinstance(limits, StructureLimits):
        raise StructureError("limits_invalid", "الحدود يجب أن تكون StructureLimits")
    state: dict = {"nodes": 0, "issues": []}
    _walk(root, "", 1, limits, state)
    return tuple(state["issues"])


def node_count(root: object) -> int:
    """عدد العقد الكلي (قاموسات وقوائم وقيم أوراق) بدقة."""
    if isinstance(root, (dict, list)):
        if isinstance(root, dict):
            total = 1
            for value in root.values():
                total += node_count(value)
            return total
        total = 1
        for item in root:
            total += node_count(item)
        return total
    return 1


def max_depth_of(root: object) -> int:
    """أقصى عمق فعلي للبنية (الجذر = 1)."""
    if isinstance(root, dict):
        if not root:
            return 1
        return 1 + max(max_depth_of(value) for value in root.values())
    if isinstance(root, list):
        if not root:
            return 1
        return 1 + max(max_depth_of(item) for item in root)
    return 1


__all__ = [
    "StructureError",
    "StructureLimits",
    "validate_structure",
    "node_count",
    "max_depth_of",
]
