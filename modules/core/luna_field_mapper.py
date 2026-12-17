"""luna_field_mapper — حاصل الحقول.

إعادة تسمية وتحويل حقول. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def map_fields(record, mapping):
        "يعيد تسمية الحقول؛ mapping: {قديم: جديد}."
        out = {}
        for key, value in record.items():
                out[mapping.get(key, key)] = value
        return out


def pick_fields(record, keys):
        "يختار حقولًا محددة فقط."
        return {key: record[key] for key in keys if key in record}


def drop_fields(record, keys):
        "يحذف حقولًا محددة."
        keys = set(keys)
        return {key: value for key, value in record.items() if key not in keys}


def rename_all(records, mapping):
        "يعيد تسمية حقول قائمة سجلات."
        return [map_fields(record, mapping) for record in records]


def coerce_types(record, coercers):
        "يحوّل أنواع حقول؛ coercers: {مفتاح: دالة}."
        out = dict(record)
        for key, func in coercers.items():
                if key in out:
                        out[key] = func(out[key])
        return out


def project_table(records, keys):
        "مصفوفة قيم لأعمدة محددة بالترتيب."
        return [[record.get(key) for key in keys] for record in records]


__all__ = [
        "map_fields", "pick_fields", "drop_fields",
        "rename_all", "coerce_types", "project_table",
]
