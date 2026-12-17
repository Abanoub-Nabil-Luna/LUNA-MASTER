# -*- coding: utf-8 -*-
"""قواعد تحقق النماذج (S-ADJ) — حقول بأخطاء مرتبة حتمية.

النماذج تحتاج تحققًا موحدًا؛ هذه القواعد تتحقق من الحقول
(إلزامية، طول، محارف مسموحة، مدى رقمي) وتعيد الأخطاء
مرتبة بالحقل ثم بالقاعدة — بلا ساعة ولا I/O.

العقد:
- القاعدة: {rule: قيمة} من (required، min_length، max_length،
  allowed_chars، min_value، max_value).
- الحقل الغائب يُعامل كفارغ — required يرفضه.
- الأخطاء: قائمة {field، rule، reason} بترتيب ثابت.
- قاعدة غير معروفة ⇒ خطأ صريح عند التعريف.
"""
from __future__ import annotations

__all__ = ["FormValidationRules", "FormError", "KNOWN_RULES"]


KNOWN_RULES = ("required", "min_length", "max_length", "allowed_chars",
               "min_value", "max_value")


class FormError(ValueError):
    """قاعدة تحقق تالفة — رسائل عربية."""


class FormValidationRules:
    """مدقق نماذج: قواعد لكل حقل — حتمي."""

    def __init__(self) -> None:
        self._fields: "dict" = {}

    def add_field(self, field: object, rules: object) -> "None":
        """يسجل قواعد حقل — قاعدة غير معروفة/تالفة ⇒ خطأ."""
        if not isinstance(field, str) or not field.strip():
            raise FormError(f"اسم الحقل مطلوب: {field!r}")
        if not isinstance(rules, dict) or not rules:
            raise FormError(f"قواعد الحقل قاموس غير فارغ: {rules!r}")
        parsed = {}
        for rule, value in rules.items():
            if rule not in KNOWN_RULES:
                raise FormError(f"قاعدة غير معروفة: {rule!r}")
            if rule == "required":
                if not isinstance(value, bool):
                    raise FormError("required منطقي")
                parsed[rule] = value
            elif rule in ("min_length", "max_length"):
                if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                    raise FormError(f"{rule} عدد غير سالب: {value!r}")
                parsed[rule] = value
            elif rule == "allowed_chars":
                if not isinstance(value, str) or not value:
                    raise FormError(f"allowed_chars سلسلة غير فارغة: {value!r}")
                parsed[rule] = value
            else:
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise FormError(f"{rule} رقمي: {value!r}")
                parsed[rule] = value
        if "min_length" in parsed and "max_length" in parsed \
                and parsed["min_length"] > parsed["max_length"]:
            raise FormError("min_length أكبر من max_length")
        if "min_value" in parsed and "max_value" in parsed \
                and parsed["min_value"] > parsed["max_value"]:
            raise FormError("min_value أكبر من max_value")
        self._fields[field.strip()] = parsed

    def validate(self, values: object) -> "dict":
        """يدقق قيمًا — يعيد صالح/أخطاء بترتيب الحقول المسجلة."""
        if not isinstance(values, dict):
            raise FormError("القيم قاموس")
        errors: "list" = []
        valid: "list" = []
        for field in self._fields:
            rules = self._fields[field]
            value = values.get(field)
            is_empty = value is None or (isinstance(value, str) and not value.strip())
            field_errors = []
            if rules.get("required") and is_empty:
                field_errors.append(("required", f"الحقل «{field}» إلزامي"))
            if not is_empty:
                if isinstance(value, str):
                    length = len(value)
                    if "min_length" in rules and length < rules["min_length"]:
                        field_errors.append(("min_length",
                                             f"أقصر من {rules['min_length']} ({length})"))
                    if "max_length" in rules and length > rules["max_length"]:
                        field_errors.append(("max_length",
                                             f"أطول من {rules['max_length']} ({length})"))
                    if "allowed_chars" in rules:
                        allowed = rules["allowed_chars"]
                        bad = [char for char in value if char not in allowed]
                        if bad:
                            field_errors.append(("allowed_chars",
                                                 f"محارف غير مسموحة: {bad[0]!r}"))
                if "min_value" in rules or "max_value" in rules:
                    if isinstance(value, bool) or not isinstance(value, (int, float)):
                        field_errors.append(("min_value", "القيمة ليست رقمية"))
                    else:
                        if "min_value" in rules and value < rules["min_value"]:
                            field_errors.append(("min_value",
                                                 f"أقل من {rules['min_value']}"))
                        if "max_value" in rules and value > rules["max_value"]:
                            field_errors.append(("max_value",
                                                 f"أكبر من {rules['max_value']}"))
            if field_errors:
                for rule, reason in field_errors:
                    errors.append({"field": field, "rule": rule, "reason": reason})
            else:
                valid.append(field)
        return {"valid": valid, "errors": errors, "ok": not errors}
