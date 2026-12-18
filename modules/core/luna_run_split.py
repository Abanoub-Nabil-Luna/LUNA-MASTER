"""luna_run_split — تقسيمات الجري.

تحليل تقسيمات سباق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def splits_consistency(splits):
        "مدى تفاوت التقسيمات (أقصى - أدنى)."
        if len(splits) < 2:
                raise ValueError("need at least 2 splits")
        values = [float(split) for split in splits]
        return round(max(values) - min(values), 2)


def negative_split(splits):
        "هل النصف الثاني أسرع من الأول؟"
        if len(splits) < 2:
                raise ValueError("need at least 2 splits")
        values = [float(split) for split in splits]
        half = len(values) // 2
        first = sum(values[:half]) / half
        second = sum(values[half:]) / (len(values) - half)
        return second < first


def slowest_split(splits):
        "أبطأ تقسيم (الفهرس والقيمة) أو None."
        if not splits:
                return None
        values = [float(split) for split in splits]
        index = max(range(len(values)), key=lambda i: values[i])
        return index, values[index]


def average_split(splits):
        "متوسط التقسيم."
        if not splits:
                raise ValueError("empty splits")
        return round(sum(float(split) for split in splits) / len(splits), 2)


def projected_finish(splits, remaining_splits):
        "زمن متوقع للنهاية (المتوسط × المتبقي)."
        average = average_split(splits)
        remaining_splits = int(remaining_splits)
        if remaining_splits < 0:
                raise ValueError("negative remaining")
        return round(average * remaining_splits, 1)


__all__ = [
    "splits_consistency", "negative_split", "slowest_split",
    "average_split", "projected_finish",
]
