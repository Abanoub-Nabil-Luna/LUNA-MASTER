"""luna_sort_by_keys — ترتيب متعدد المعايير.

ترتيب قواميس بمفاتيح متعددة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sort_by_keys(items, keys):
        "يرتب حسب مفاتيح متتالية (قاموس مفاتيح)."
        out = list(items)
        for key_name, direction in reversed(list(keys)):
                reverse = str(direction).lower().startswith("desc")
                out.sort(key=lambda item: item.get(key_name), reverse=reverse)
        return out


def sort_records(records, key, reverse=False):
        "ترتيب سجلات بحقل واحد."
        return sorted(records, key=lambda r: r.get(key), reverse=reverse)


def sort_by_length(values, reverse=False):
        "يرتب النصوص بطولها ثم قيمة."
        return sorted(values, key=lambda v: (len(str(v)), v), reverse=reverse)


def sort_mixed_safe(values):
        "ترتيب آمن لأنواع مختلطة."
        def sort_key(value):
                if isinstance(value, bool):
                        return (0, int(value), "")
                if isinstance(value, (int, float)):
                        return (0, value, "")
                return (1, 0, str(value))
        return sorted(values, key=sort_key)


def multi_level_compare(a, b, keys):
        "مقارنة زوجين حسب مفاتيح متعددة."
        for key_name, direction in keys:
            sign = 1 if str(direction).lower().startswith("desc") else -1
            if a.get(key_name) != b.get(key_name):
                if a.get(key_name) is None:
                        return 1
                if b.get(key_name) is None:
                        return -1
                return sign * (-1 if a[key_name] < b[key_name] else 1)
        return 0


def stable_rank(items, key_name):
        "يرجع مراتب مع حماية التعادل بالترتيب الأصلي."
        order = sorted(range(len(items)), key=lambda i: (items[i].get(key_name) is None, items[i].get(key_name), i))
        ranks = {}
        for rank, index in enumerate(order, start=1):
                ranks[index] = rank
        return [ranks[i] for i in range(len(items))]


def group_sorted_top(items, key_name, count):
        "أعلى count بعد الترتيب."
        return sort_records(items, key_name, reverse=True)[: max(0, int(count))]


__all__ = [
        "sort_by_keys", "sort_records", "sort_by_length", "sort_mixed_safe",
        "multi_level_compare", "stable_rank", "group_sorted_top",
]
