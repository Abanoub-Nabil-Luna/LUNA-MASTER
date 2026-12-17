"""luna_table_sort — فرز صفوف جداول متعددة المفاتيح بأنواع مرنة.

يدعم اتجاهات متعددة، فرز None، وفرز طبيعي للأرقام داخل نصوص.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def natural_key(value):
    "مفتاح فرز طبيعي: أرقام داخل النص تُقارن رقميًا."
    text = "" if value is None else str(value)
    parts = _re.split(r"(\d+)", text)
    out = []
    for part in parts:
        if part.isdigit():
            out.append((1, int(part), ""))
        else:
            out.append((0, 0, part.lower()))
    return out


def sort_rows(rows, key=None, reverse=False):
    "فرز صفوف بمفتاح عمود واحد."
    if key is None:
        return sorted(rows, key=_row_key, reverse=reverse)
    return sorted(rows, key=lambda r: _cell_key(r[key]), reverse=reverse)


def _row_key(row):
    return _cell_key(row)


def _cell_key(value):
    if value is None:
        return (0, 0, "")
    if isinstance(value, bool):
        return (2, int(value), "")
    if isinstance(value, (int, float)):
        return (2, value, "")
    return (3, 0, natural_key(value))


def multi_sort(rows, specs):
    "فرز بمفاتيح متعددة: قائمة (عمود، عكسي)."
    data = list(rows)
    for column, reverse in reversed(specs):
        data.sort(key=lambda r: _cell_key(r[column]), reverse=reverse)
    return data


def sort_by_length(rows, key=None, reverse=False):
    "فرز حسب طول النص."
    pick = (lambda r: len(str(r[key]))) if key is not None else (lambda r: len(str(r)))
    return sorted(rows, key=pick, reverse=reverse)


def group_by(rows, key):
    "يجمع الصفوف حسب قيمة عمود."
    groups = {}
    for row in rows:
        value = row[key]
        groups.setdefault(value, []).append(row)
    return groups


def group_count(rows, key):
    "عدّادات المجموعات."
    counts = {}
    for row in rows:
        value = row[key]
        counts[value] = counts.get(value, 0) + 1
    return counts


def top_n(rows, key, n, reverse=True):
    "أعلى n صفوف حسب مفتاح."
    if n < 0:
        raise ValueError("n must be >= 0")
    return sort_rows(rows, key=key, reverse=reverse)[:n]


def rank(rows, key, reverse=True):
    "يرتب الصفوف مع الترتيب الدرجي (نفس القيمة = نفس الرتبة)."
    ordered = sort_rows(rows, key=key, reverse=reverse)
    ranked = []
    rank_value = 0
    prev = object()
    for index, row in enumerate(ordered):
        current = row[key]
        if index == 0 or not _values_equal(current, prev):
            rank_value = index + 1
        ranked.append((rank_value, row))
        prev = current
    return ranked


def _values_equal(a, b):
    try:
        return a == b
    except Exception:
        return False


def dedupe_stable(rows, key=None):
    "يزيل المكرر مع الحفاظ على الترتيب."
    seen = set()
    out = []
    for row in rows:
        marker = row if key is None else row[key]
        marker = str(marker)
        if marker not in seen:
            seen.add(marker)
            out.append(row)
    return out


def paginate(rows, page=1, size=10):
    "تقسيم لصفحات."
    if page < 1 or size < 1:
        raise ValueError("page and size must be >= 1")
    start = (page - 1) * size
    return rows[start:start + size]


__all__ = [
    "natural_key", "sort_rows", "multi_sort", "sort_by_length",
    "group_by", "group_count", "top_n", "rank", "dedupe_stable",
    "paginate",
]
