# -*- coding: utf-8 -*-
"""تحقق آمن من الإعدادات والمخططات، مع تحميل محلي محدود الحجم.

تعيد الدوال (الإعدادات النظيفة، الأخطاء) بدل تسريب استثناءات بيانات المستخدم.
تُنسخ القيم المركبة دفاعيًا، وتُرفض القيم غير المحدودة والمخططات غير الصالحة.
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any

from .path_safety import has_reparse_component, path_lock

_MAX_CONFIG_BYTES = 1_048_576

_TYPES = {
    "str": str,
    "int": int,
    "float": (int, float),
    "bool": bool,
    "list": list,
    "dict": dict,
}


def _validate_value(key: str, value: Any, rule: dict) -> tuple[Any, list[str]]:
    """Validate one value against a schema rule without exposing raw exceptions."""
    errors: list[str] = []
    type_name = rule.get("type", "str")
    expected = _TYPES.get(type_name)
    if expected is None:
        return None, [f"{key}: unknown schema type {type_name!r}"]

    if type_name in ("int", "float") and isinstance(value, bool):
        return None, [f"{key}: expected {type_name}, got bool"]
    if not isinstance(value, expected):
        return None, [f"{key}: expected {type_name}, got {type(value).__name__}"]

    if type_name == "float":
        try:
            value = float(value)
        except (TypeError, ValueError, OverflowError):
            return None, [f"{key}: expected a finite number"]
        if not math.isfinite(value):
            return None, [f"{key}: expected a finite number"]
    elif type_name == "int":
        value = int(value)

    choices = rule.get("choices")
    if choices is not None:
        if isinstance(choices, (str, bytes)) or not isinstance(
            choices, (list, tuple, set, frozenset)
        ):
            return None, [f"{key}: schema choices must be a list, tuple, or set"]
        try:
            if choices and value not in choices:
                return None, [f"{key}: value is not in the allowed choices"]
        except Exception:
            return None, [f"{key}: schema choices are invalid"]

    if type_name in ("int", "float"):
        for bound_name, comparator in (("min", lambda a, b: a < b),
                                        ("max", lambda a, b: a > b)):
            if bound_name not in rule:
                continue
            bound = rule[bound_name]
            if (
                isinstance(bound, bool)
                or not isinstance(bound, (int, float))
                or (isinstance(bound, float) and not math.isfinite(bound))
            ):
                return None, [f"{key}: schema {bound_name} must be a finite number"]
            if comparator(value, bound):
                return None, [f"{key}: value violates {bound_name} bound"]

    try:
        return copy.deepcopy(value), errors
    except Exception:
        return None, [f"{key}: value could not be copied safely"]


def validate_config(schema: dict, config: dict | None) -> tuple[dict, list[str]]:
    """Return (clean_config, errors); malformed input is reported, never raised."""
    if not isinstance(schema, dict):
        return {}, ["schema: expected dict"]
    if config is None:
        config = {}
    elif not isinstance(config, dict):
        return {}, ["config: expected dict"]

    clean: dict = {}
    errors: list[str] = []
    for key, rule in schema.items():
        if not isinstance(key, str) or not key:
            errors.append(f"schema: invalid field name {key!r}")
            continue
        if not isinstance(rule, dict):
            errors.append(f"{key}: schema rule must be a dict")
            continue

        required = rule.get("required", False)
        if not isinstance(required, bool):
            errors.append(f"{key}: schema required must be bool")
            continue

        # مخطط غير صالح يُرفض حتى بلا قيمة حاضرة — لا صمت على نوع غير معروف.
        type_name = rule.get("type", "str")
        if type_name not in _TYPES:
            errors.append(f"{key}: unknown schema type {type_name!r}")
            continue

        present = key in config and config[key] is not None
        if not present:
            if required:
                errors.append(f"{key}: required")
                continue
            if "default" not in rule:
                continue
            if rule["default"] is None:
                clean[key] = None
                continue
            value, value_errors = _validate_value(key, rule["default"], rule)
            if value_errors:
                errors.extend(f"{key}: invalid default ({error})" for error in value_errors)
                continue
            clean[key] = value
            continue

        value, value_errors = _validate_value(key, config[key], rule)
        if value_errors:
            errors.extend(value_errors)
            continue
        clean[key] = value

    # Extra keys are reported instead of being silently accepted or persisted.
    for key in config:
        if key not in schema:
            errors.append(f"{key}: unknown key (not in schema)")
    return clean, errors


def load_validated_config(path: str | Path, schema: dict) -> tuple[dict, list[str]]:
    """Load bounded JSON from a local non-redirected path, then validate it.

    A missing file yields schema defaults. Symlinks/reparse points, oversized
    files, malformed JSON, and non-object roots fail closed with an empty config
    plus explicit errors; no fallback to unvalidated raw values is performed.
    """
    target = Path(path).expanduser()
    try:
        if has_reparse_component(target):
            empty, errors = validate_config(schema, {})
            errors.append("file error: redirected or unsafe config path")
            return empty, errors

        with path_lock(target):
            if has_reparse_component(target):
                empty, errors = validate_config(schema, {})
                errors.append("file error: redirected or unsafe config path")
                return empty, errors
            if not target.exists():
                return validate_config(schema, {})
            if target.stat().st_size > _MAX_CONFIG_BYTES:
                empty, errors = validate_config(schema, {})
                errors.append("file error: config exceeds the size limit")
                return empty, errors
            raw = target.read_text(encoding="utf-8")
            if has_reparse_component(target):
                empty, errors = validate_config(schema, {})
                errors.append("file error: config path changed during read")
                return empty, errors
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            empty, errors = validate_config(schema, {})
            errors.append("config: expected dict")
            errors.append("file error: JSON root must be an object")
            return empty, errors
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        empty, errors = validate_config(schema, {})
        errors.append(f"file error: {type(exc).__name__}")
        return empty, errors
    return validate_config(schema, parsed)
