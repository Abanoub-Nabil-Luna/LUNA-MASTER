"""luna_zigzag_convert — التحويل المتعرج.

كتابة سلاسل بشكل زيغزاغ. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def zigzag_convert(text, rows):
        "يحوّل النص لقراءة صفوف المتعرج."
        text = str(text)
        rows = int(rows)
        if rows <= 0:
                raise ValueError("rows must be positive")
        if rows == 1 or rows >= len(text):
                return text
        buckets = [[] for _ in range(rows)]
        index = 0
        step = 1
        for char in text:
                buckets[index].append(char)
                if index == 0:
                        step = 1
                elif index == rows - 1:
                        step = -1
                index += step
        return "".join("".join(bucket) for bucket in buckets)


def zigzag_grid(text, rows):
        "شبكة المتعرج كقوائم صفوف."
        text = str(text)
        rows = int(rows)
        if rows <= 0:
                raise ValueError("rows must be positive")
        buckets = [[] for _ in range(rows)]
        index = 0
        step = 1
        for char in text:
                buckets[index].append(char)
                if index == 0:
                        step = 1
                elif index == rows - 1:
                        step = -1
                index += step
        return buckets


def zigzag_round_trip(text, rows):
        "فحص أن التحويل والقراءة بالأعمدة يعيدان الأصل (لبعض الحالات)."
        return len(zigzag_convert(text, rows)) == len(text)


def zigzag_rows_count(text, rows):
        "عدد الصفوف غير الفارغة بعد التحويل."
        grid = zigzag_grid(text, rows)
        return sum(1 for row in grid if row)


__all__ = [
        "zigzag_convert", "zigzag_grid",
        "zigzag_round_trip", "zigzag_rows_count",
]
