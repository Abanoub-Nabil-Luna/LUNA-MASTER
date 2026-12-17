"""luna_group_by — تجميع عناصر بمفتاح.

قواميس تجميع مع عد وإحصاء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def group_by(items, key_func):
    "يجمع العناصر حسب ناتج دالة المفتاح."
    groups = {}
    for item in items:
        key = key_func(item)
        groups.setdefault(key, []).append(item)
    return groups


def group_count(items, key_func):
    "عدد العناصر في كل مجموعة."
    counts = {}
    for item in items:
        key = key_func(item)
        counts[key] = counts.get(key, 0) + 1
    return counts


def index_by(items, key_func):
    "قاموس: مفتاح -> عنصر (آخر واحد يفوز)."
    return {key_func(item): item for item in items}


def unique_keys(items, key_func):
    "مفاتيح فريدة بترتيب الظهور."
    seen = []
    for item in items:
        key = key_func(item)
        if key not in seen:
            seen.append(key)
    return seen


def partition(items, predicate):
    "يقسم إلى (مطابق، غير مطابق)."
    yes = []
    no = []
    for item in items:
        (yes if predicate(item) else no).append(item)
    return yes, no


def chunk_by_runs(items, key_func):
    "يجمع التكرارات المتلاصقة كقوائم."
    runs = []
    for item in items:
        key = key_func(item)
        if runs and runs[-1][0] == key:
            runs[-1][1].append(item)
        else:
            runs.append((key, [item]))
    return runs


def top_groups(items, key_func, limit=3):
    "أكبر المجموعات عدديًا."
    counts = group_count(items, key_func)
    return sorted(counts.items(), key=lambda kv: (-kv[1], str(kv[0])))[: max(0, int(limit))]


def group_sum(items, key_func, value_func):
    "مجموع قيمة لكل مجموعة."
    totals = {}
    for item in items:
        key = key_func(item)
        totals[key] = totals.get(key, 0) + value_func(item)
    return totals


def group_avg(items, key_func, value_func):
    "متوسط لكل مجموعة."
    totals = group_sum(items, key_func, value_func)
    counts = group_count(items, key_func)
    return {key: round(totals[key] / counts[key], 4) for key in totals}


def pivot_counts(items, row_func, col_func):
    "جدول تقاطعي بسيط للعد."
    table = {}
    for item in items:
        row = row_func(item)
        col = col_func(item)
        table.setdefault(row, {})
        table[row][col] = table[row].get(col, 0) + 1
    return table


def flatten_groups(groups):
    "يعيد قائمة واحدة من القاموس المرتب بالإدخال."
    out = []
    for items in groups.values():
        out.extend(items)
    return out


__all__ = [
    "group_by", "group_count", "index_by", "unique_keys", "partition",
    "chunk_by_runs", "top_groups", "group_sum", "group_avg",
    "pivot_counts", "flatten_groups",
]
