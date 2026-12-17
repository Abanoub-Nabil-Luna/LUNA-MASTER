"""luna_portion_split — تقسيم الحصص.

أدوات تقسيم الكميات بين حصص. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def split_total(total, portions):
        "حصة متساوية من الكمية."
        total = float(total)
        portions = int(portions)
        if portions <= 0:
                raise ValueError("portions must be positive")
        return round(total / portions, 2)


def even_parts(total, parts):
        "تقسيم صحيح متساوٍ مع توزيع الباقي."
        total = int(total)
        parts = int(parts)
        if parts <= 0:
                raise ValueError("parts must be positive")
        if total < 0:
                raise ValueError("negative total")
        base, rem = divmod(total, parts)
        return [base + 1 if i < rem else base for i in range(parts)]


def split_by_ratios(total, ratios):
        "تقسيم بنسب مع تطبيعها."
        total = float(total)
        values = [float(r) for r in ratios]
        if not values:
                raise ValueError("empty ratios")
        if total < 0:
                raise ValueError("negative total")
        if any(r < 0 for r in values):
                raise ValueError("negative ratio")
        s = sum(values)
        if s <= 0:
                raise ValueError("ratios sum must be positive")
        return [round(total * r / s, 2) for r in values]


def split_by_counts(total, counts):
        "تقسيم صحيح تناسبي (أكبر الباقي أولًا)."
        total = int(total)
        counts = [int(c) for c in counts]
        if not counts:
                raise ValueError("empty counts")
        if total < 0:
                raise ValueError("negative total")
        if any(c < 0 for c in counts):
                raise ValueError("negative count")
        s = sum(counts)
        if s == 0:
                raise ValueError("counts sum must be positive")
        raw = [total * c / s for c in counts]
        floors = [int(x // 1) for x in raw]
        rem = total - sum(floors)
        order = sorted(range(len(counts)), key=lambda i: raw[i] - floors[i], reverse=True)
        for i in order[:rem]:
                floors[i] += 1
        return floors


def leftover_after(total, portion_size):
        "عدد الحصص الكاملة والمتبقي."
        total = float(total)
        portion_size = float(portion_size)
        if portion_size <= 0:
                raise ValueError("portion_size must be positive")
        if total < 0:
                raise ValueError("negative total")
        count = int(total // portion_size)
        return count, round(total - count * portion_size, 2)


__all__ = [
    "split_total", "even_parts", "split_by_ratios",
    "split_by_counts", "leftover_after",
]
