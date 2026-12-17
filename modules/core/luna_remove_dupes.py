"""luna_remove_dupes — إزالة التكرار بمفاتيح وحدود.

حفظ الترتيب وتكرارات مقاربة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def unique(items):
    "عناصر فريدة بترتيب الظهور."
    seen = set()
    out = []
    for item in items:
        key = item
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def unique_by(items, key_func):
    "فريد حسب مفتاح."
    seen = set()
    out = []
    for item in items:
        key = key_func(item)
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def duplicates(items):
    "قائمة القيم المكررة مرة واحدة لكل قيمة."
    counts = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return [value for value, count in counts.items() if count > 1]


def duplicate_indices(items):
    "فهارس القيم المكررة بعد أول ظهور."
    first_seen = {}
    out = []
    for index, item in enumerate(items):
        if item in first_seen:
            out.append(index)
        else:
            first_seen[item] = index
    return out


def dedupe_sorted_pairs(pairs):
    "يحذف الأزواج المقلوبة المتكررة (أ، ب) = (ب، أ)."
    seen = set()
    out = []
    for first, second in pairs:
        key = (min(first, second), max(first, second))
        if key not in seen:
            seen.add(key)
            out.append((first, second))
    return out


def keep_counts(items, max_each=1):
    "يسمح بحد أقصى لكل قيمة."
    max_each = int(max_each)
    if max_each < 1:
        raise ValueError("max_each must be >= 1")
    counts = {}
    out = []
    for item in items:
        current = counts.get(item, 0)
        if current < max_each:
            out.append(item)
            counts[item] = current + 1
    return out


def remove_adjacent_dupes(items):
    "يحذف التكرارات المتلاصقة فقط."
    out = []
    for item in items:
        if not out or out[-1] != item:
            out.append(item)
    return out


def fuzzy_unique(texts, normalize_func):
    "فريد بعد تطبيع (مثل إزالة تشكيل)."
    return unique_by(texts, normalize_func)


def count_unique(items):
    "عدد القيم الفريدة."
    return len(set(items))


def unique_ratio(items):
    "نسبة الفريد من الإجمالي."
    total = len(list(items))
    if total == 0:
        return 0.0
    return round(count_unique(items) / total, 4)


__all__ = [
    "unique", "unique_by", "duplicates", "duplicate_indices",
    "dedupe_sorted_pairs", "keep_counts", "remove_adjacent_dupes",
    "fuzzy_unique", "count_unique", "unique_ratio",
]
