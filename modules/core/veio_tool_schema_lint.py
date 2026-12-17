# -*- coding: utf-8 -*-
"""لينت مخططات الأدوات (النظام 52b) — فحص ثابت لأدلة أدوات الوكيل قبل التسجيل.

أدلة الأدوات هي واجهة الوكيل؛ مخطط سيئ = نداءات فاشلة وقت التشغيل.
هذا اللينت يفحص المخطط قبل التسجيل: نوع parameter كائن، خصائص مذكورة
في required موجودة فعلًا، أوصاف غير فارغة، أسماء snake_case — أخطاء
وتحذيرات مرقّمة بمسارات معلنة، حتمي وبلا I/O.

العقد:
- مخطط أداة: {name, description, parameters}: parameters على الأقل كائن ذو properties.
- الخطأ (E): يمنع التسجيل. التحذير (W): يمر مع ملاحظة.
- كل نتيجة: {code, path, message} — المسارات بصيغة dotted.
- الخلاصة: {valid, errors, warnings}.
"""
from __future__ import annotations

import re
from typing import Iterable, Mapping

__all__ = ["lint_tool_schema", "lint_tool_catalog", "SchemaLintError"]

_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_TYPE_ALIASES = {"object", "string", "number", "integer", "boolean", "array"}


class SchemaLintError(ValueError):
    """إدخال لينت غير صالح نفسه — رسائل عربية."""


def _lint_one(schema: Mapping) -> list:
    """يفحص مخطط أداة واحدة ويعيد القضايا (نوع، كود، مسار، رسالة)."""
    issues: list = []

    def issue(kind: str, code: str, path: str, message: str) -> None:
        issues.append({"kind": kind, "code": code, "path": path, "message": message})

    tool_name = str(schema.get("name", "")).strip()
    if not tool_name:
        issue("error", "E_NAME_MISSING", "", "اسم الأداة مفقود")
    elif not _NAME_RE.match(tool_name):
        issue("error", "E_NAME_FORMAT", "", f"اسم الأداة ليس snake_case صحيح: {tool_name!r}")

    description = str(schema.get("description", "")).strip()
    if not description:
        issue("warning", "W_NO_DESCRIPTION", "", f"الأداة {tool_name} بلا وصف")
    elif len(description) < 8:
        issue("warning", "W_SHORT_DESCRIPTION", "", f"وصف {tool_name} قصير جدًا")

    parameters = schema.get("parameters")
    if not isinstance(parameters, Mapping):
        issue("error", "E_PARAMS_NOT_OBJECT", "parameters", "parameters يجب أن يكون كائنًا")
        return issues
    ptype = str(parameters.get("type", "")).strip().lower()
    if ptype not in _TYPE_ALIASES:
        issue("error", "E_PARAMS_BAD_TYPE", "parameters.type", f"نوع parameters غير معروف: {ptype!r}")
        return issues
    if ptype != "object":
        return issues

    properties = parameters.get("properties")
    if not isinstance(properties, Mapping):
        issue("error", "E_NO_PROPERTIES", "parameters.properties", "خصائص parameters مفقودة")
        return issues

    required = parameters.get("required", [])
    if not isinstance(required, (list, tuple)):
        issue("error", "E_REQUIRED_NOT_LIST", "parameters.required", "required ليست قائمة")
        required = []
    for item in required:
        if not isinstance(item, str):
            issue("error", "E_REQUIRED_BAD_ITEM", "parameters.required", f"عنصر غير نصي: {item!r}")
            continue
        if item not in properties:
            issue("error", "E_REQUIRED_UNKNOWN", f"parameters.required.{item}",
                  f"مطلوب {item} لكنه ليس من الخصائص")

    for prop_name, prop_spec in properties.items():
        prop_path = f"parameters.properties.{prop_name}"
        if not isinstance(prop_name, str) or not _NAME_RE.match(prop_name):
            issue("error", "E_PROP_NAME", prop_path, f"اسم خاصية ليس snake_case: {prop_name!r}")
        if not isinstance(prop_spec, Mapping):
            issue("error", "E_PROP_NOT_OBJECT", prop_path, "تعريف الخاصية ليس كائنًا")
            continue
        prop_type = str(prop_spec.get("type", "")).strip().lower()
        if prop_type not in _TYPE_ALIASES:
            issue("error", "E_PROP_BAD_TYPE", f"{prop_path}.type", f"نوع غير معروف: {prop_type!r}")
        if "description" not in prop_spec or not str(prop_spec.get("description", "")).strip():
            issue("warning", "W_PROP_NO_DESC", prop_path, f"الخاصية {prop_name} بلا وصف")
    return issues


def lint_tool_schema(schema: Mapping) -> dict:
    """يفحص مخطط أداة واحدة — الخلاصة valid فقط بلا أخطاء E."""
    if not isinstance(schema, Mapping):
        raise SchemaLintError("المخطط نفسه ليس خريطة")
    issues = _lint_one(schema)
    errors = [i for i in issues if i["kind"] == "error"]
    warnings = [i for i in issues if i["kind"] == "warning"]
    return {"valid": not errors, "errors": errors, "warnings": warnings}


def lint_tool_catalog(schemas: Iterable) -> dict:
    """يفحص كتالوج أدوات كاملًا — يعيد لكل أداة خلاصتها مع مؤشرها."""
    if isinstance(schemas, Mapping):
        raise SchemaLintError("مرّر قائمة مخططات لا مخططًا واحدًا")
    results: list = []
    names: list = []
    for index, schema in enumerate(schemas):
        if not isinstance(schema, Mapping):
            raise SchemaLintError(f"عنصر {index} ليس خريطة")
        report = lint_tool_schema(schema)
        results.append({"index": index, **report})
        name = str(schema.get("name", "")).strip()
        if name:
            names.append(name)
    if len(names) != len(set(names)):
        raise SchemaLintError("أسماء أدوات مكررة في الكتالوج")
    all_valid = all(result["valid"] for result in results)
    return {"all_valid": all_valid, "count": len(results), "results": results}
