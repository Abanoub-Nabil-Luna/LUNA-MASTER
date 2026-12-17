"""luna_record_filter — فلتر السجلات.

تصفية سجلات قاموسية بشروط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def filter_by_field(records, field, value):
        "سجلات قيمة حقلها مساوية."
        return [record for record in records if record.get(field) == value]


def filter_by_predicate(records, predicate):
        "سجلات تحقق دالة."
        return [record for record in records if predicate(record)]


def filter_numeric_range(records, field, low, high):
        "سجلات قيمة رقمية ضمن مدى شامل."
        out = []
        for record in records:
                value = record.get(field)
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                        if low <= value <= high:
                                out.append(record)
        return out


def sort_records(records, field, descending=False):
        "يرتب السجلات حقلًا (الناقص في الآخر)."
        present = [r for r in records if field in r]
        absent = [r for r in records if field not in r]
        present.sort(key=lambda r: r[field], reverse=descending)
        return present + absent


def unique_by(records, field):
        "أول سجل لكل قيمة حقل."
        seen = set()
        out = []
        for record in records:
                key = record.get(field)
                if key not in seen:
                        seen.add(key)
                        out.append(record)
        return out


def group_count(records, field):
        "عدد السجلات لكل قيمة."
        counts = {}
        for record in records:
                key = record.get(field)
                counts[key] = counts.get(key, 0) + 1
        return counts


__all__ = [
        "filter_by_field", "filter_by_predicate", "filter_numeric_range",
        "sort_records", "unique_by", "group_count",
]
