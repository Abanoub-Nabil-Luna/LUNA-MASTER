"""luna_sort_rows_by — ترتيب الصفوف.

ترتيب متعدد المفاتيح. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sort_rows_by(rows, keys):
        "يرتب بمفاتيح متعددة؛ keys: [(حقل, تنازلي؟)]."
        out = list(rows)
        for field, descending in reversed(keys):
                present = [r for r in out if field in r]
                absent = [r for r in out if field not in r]
                present.sort(key=lambda r: r[field], reverse=descending)
                out = present + absent
        return out


def sort_by_length(values, descending=False):
        "يرتب النصوص بالطول ثم أبجديًا."
        return sorted(values, key=lambda v: (len(v), v), reverse=descending)


def stable_rank_order(pairs):
        "يرتب أزواج (اسم, نقاط) تنازليًا بالنقاط ثابتًا بالاسم."
        return sorted(pairs, key=lambda pair: (-pair[1], pair[0]))


def multi_key_max(rows, keys):
        "أكبر صف بمفاتيح مرتبة."
        if not rows:
                return None
        return sort_rows_by(rows, [(k, True) for k in keys])[0]


def is_sorted_by(rows, field):
        "هل مرتبة تصاعديًا بالحقل؟"
        present = [r[field] for r in rows if field in r]
        return all(present[i] <= present[i + 1] for i in range(len(present) - 1))


__all__ = [
        "sort_rows_by", "sort_by_length", "stable_rank_order",
        "multi_key_max", "is_sorted_by",
]
