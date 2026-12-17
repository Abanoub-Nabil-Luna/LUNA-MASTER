"""luna_radix_sort — ترتيب أساسي LSD.

أعداد صحيحة غير سالبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _stable_pass(values, exponent, base):
        buckets = [[] for _ in range(base)]
        for value in values:
                digit = (value // exponent) % base
                buckets[digit].append(value)
        out = []
        for bucket in buckets:
                out.extend(bucket)
        return out


def radix_sort(values, base=10):
        "يرتب أعدادًا غير سالبة بأسلوب LSD."
        values = [int(v) for v in values]
        if not values:
                return []
        if any(v < 0 for v in values):
                raise ValueError("radix sort needs non-negative values")
        base = int(base)
        if base < 2:
                raise ValueError("base must be at least 2")
        result = list(values)
        exponent = 1
        while exponent <= max(result):
                result = _stable_pass(result, exponent, base)
                exponent *= base
        return result


def radix_sort_keys(items, key, base=10):
        "يرتب عناصرًا بمفتاح صحيح غير سالب."
        keys = [int(key(item)) for item in items]
        if any(k < 0 for k in keys):
                raise ValueError("keys must be non-negative")
        if not items:
                return []
        order = radix_sort(range(len(items)), base) if False else _order_indices(keys, base)
        return [items[index] for index in order]


def _order_indices(keys, base):
        indexed = list(range(len(keys)))
        result = list(keys)
        positions = sorted(range(len(keys)), key=lambda i: result[i])
        positions.sort(key=lambda i: result[i])
        max_key = max(keys) if keys else 0
        exponent = 1
        ordered = list(range(len(keys)))
        while exponent <= max_key:
                buckets = [[] for _ in range(base)]
                for index in ordered:
                        buckets[(keys[index] // exponent) % base].append(index)
                ordered = [index for bucket in buckets for index in bucket]
                exponent *= base
        return ordered


def most_significant_digit(value):
        "أهم منزلة."
        value = int(value)
        if value < 0:
                raise ValueError("negative unsupported")
        while value >= 10:
                value //= 10
        return value


def digit_count(value, base=10):
        "عدد المنازل."
        value = int(value)
        base = int(base)
        if base < 2:
                raise ValueError("base must be at least 2")
        if value < 0:
                value = abs(value)
        if value == 0:
                return 1
        count = 0
        while value:
                count += 1
                value //= base
        return count


__all__ = ["radix_sort", "radix_sort_keys", "most_significant_digit", "digit_count"]
