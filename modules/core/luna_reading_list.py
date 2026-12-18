"""luna_reading_list — قائمة القراءة.

إدارة الكتب وسرعة القراءة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PAGES_PER_HOUR = 30


def reading_hours(pages):
        "ساعات قراءة كتاب."
        pages = int(pages)
        if pages < 0:
                raise ValueError("negative pages")
        return round(pages / PAGES_PER_HOUR, 2)


def finish_date(pages, pages_per_day):
        "أيام إتمام الكتاب."
        pages = int(pages)
        pages_per_day = int(pages_per_day)
        if pages < 0 or pages_per_day <= 0:
                raise ValueError("bad input")
        import math
        return int(math.ceil(pages / pages_per_day))


def mark_finished(books, title):
        "تعليم كتاب كمنتهي."
        if not isinstance(books, dict):
                raise ValueError("books must be dict")
        if title not in books:
                raise KeyError("unknown book")
        books[title]["done"] = True
        return books[title]


def unfinished(books):
        "الكتب غير المنتهية."
        if not isinstance(books, dict):
                raise ValueError("books must be dict")
        return sorted(t for t, info in books.items() if not info.get("done", False))


def year_plan(books_per_month):
        "خطة القراءة السنوية."
        books_per_month = int(books_per_month)
        if books_per_month < 0:
                raise ValueError("negative count")
        return {"year": books_per_month * 12, "pages": books_per_month * 12 * 250}


__all__ = [
    "PAGES_PER_HOUR", "reading_hours", "finish_date",
    "mark_finished", "unfinished", "year_plan",
]
