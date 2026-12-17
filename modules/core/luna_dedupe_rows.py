"""luna_dedupe_rows — إزالة تكرار الصفوف.

صفوف فريدة بحسب أعمدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def dedupe_rows(rows, keys=None):
        "يحذف الصفوف المكررة (كاملة أو بحسب أعمدة)."
        seen = set()
        out = []
        for row in rows:
                if keys is None:
                        marker = tuple(sorted(row.items())) if isinstance(row, dict) else tuple(row)
                else:
                        marker = tuple(row.get(k) for k in keys) if isinstance(row, dict) else tuple(row[i] for i in keys)
                if marker not in seen:
                        seen.add(marker)
                        out.append(row)
        return out


def duplicate_count(rows, keys=None):
        "عدد الصفوف المكررة المحذوفة."
        return len(rows) - len(dedupe_rows(rows, keys))


def duplicate_groups(rows, keys):
        "مجموعات التكرار؛ يعيد قاموس مفتاح->عدد."
        groups = {}
        for row in rows:
                marker = tuple(row.get(k) for k in keys) if isinstance(row, dict) else tuple(row[i] for i in keys)
                groups[marker] = groups.get(marker, 0) + 1
        return {key: count for key, count in groups.items() if count > 1}


def keep_last(rows, keys):
        "يبقي آخر ظهور لكل مفتاح."
        out = dedupe_rows(list(reversed(rows)), keys)
        return list(reversed(out))


def distinct_values(rows, field):
        "القيم المميزة لحقل مرتبة."
        values = {row.get(field) for row in rows if isinstance(row, dict)}
        return sorted(values, key=str)


__all__ = [
        "dedupe_rows", "duplicate_count", "duplicate_groups",
        "keep_last", "distinct_values",
]
