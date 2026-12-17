"""luna_schema_check_lite — فاحص مخطط مصغر.

فحص أنواع الحقول بسجلات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def check_types(records, schema):
        "يفحص الأنواع؛ schema: {حقل: نوع}. يعيد أخطاء."
        errors = []
        for index, record in enumerate(records):
                for field, expected in schema.items():
                        value = record.get(field)
                        if value is None:
                                continue
                        if expected is int and isinstance(value, bool):
                                errors.append((index, field, "type"))
                        elif not isinstance(value, expected):
                                errors.append((index, field, "type"))
        return errors


def missing_fields(records, required):
        "الحقول الناقصة لكل سجل."
        issues = []
        for index, record in enumerate(records):
                absent = [field for field in required if field not in record]
                if absent:
                        issues.append((index, tuple(absent)))
        return issues


def extra_fields(records, allowed):
        "الحقول الزائدة عن المسموح."
        allowed = set(allowed)
        issues = []
        for index, record in enumerate(records):
            extra = tuple(sorted(set(record) - allowed))
            if extra:
                    issues.append((index, extra))
        return issues


def schema_valid(records, schema, required=()):
        "هل كل السجلات سليمة؟"
        return not check_types(records, schema) and not missing_fields(records, required)


def infer_types(records):
        "يستنتج نوع كل حقل من أول قيمة غير فارغة."
        types = {}
        for record in records:
                for key, value in record.items():
                        if key in types or value is None:
                                continue
                        if isinstance(value, bool):
                                types[key] = "bool"
                        elif isinstance(value, int):
                                types[key] = "int"
                        elif isinstance(value, float):
                                types[key] = "float"
                        elif isinstance(value, str):
                                types[key] = "str"
                        else:
                                types[key] = "other"
        return types


__all__ = [
        "check_types", "missing_fields", "extra_fields",
        "schema_valid", "infer_types",
]
