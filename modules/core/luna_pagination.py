"""Deterministic list pagination with exact page arithmetic (pure).

Slices an ordered list into pages of a fixed size with exact, honest
arithmetic: عدد الصفحات محسوب لا مقرب صامتًا، وصف خارج المدى يرفض برمز
واضح بدل قائمة فارغة خادعة، وسياق «هل توجد صفحة تالية/سابقة» دقيق. بلا
حالة — دوال صرفة قابلة للاختبار.

Design:
- paginate(items, page, size): (عناصر الصفحة، إجمالي الصفحات، فهارس)؛
- الصفحات تبدأ من 1؛ آخر صفحة قد تكون جزئية بوضوح؛
- page_bounds: من أين إلى أين (فهارس شاملة/حصرية) مفحوصة؛
- page_labels: أرقام صفحات معقولة للعرض بإطار حول الحالية؛
- كل الأخطاء بأكواد واضحة.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود صارمة.
_MAX_ITEMS = 100_000
_MAX_SIZE = 1_000
_MAX_PAGE = 100_000


class PaginationError(ValueError):
    """خطأ ترقيم الصفحات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def page_count(total: int, size: int) -> int:
    """عدد الصفحات الدقيق (0 لعناصر = 0 صفحات)."""
    for name, value in (("total", total), ("size", size)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise PaginationError(name + "_invalid", name + " عدد صحيح غير سالب")
    if size == 0:
        raise PaginationError("size_invalid", "حجم الصفحة موجب على الأقل")
    if size > _MAX_SIZE:
        raise PaginationError("size_invalid", "حجم الصفحة يتجاوز السقف: " + str(_MAX_SIZE))
    if total > _MAX_ITEMS:
        raise PaginationError("total_invalid", "الإجمالي يتجاوز السقف: " + str(_MAX_ITEMS))
    if total == 0:
        return 0
    return (total + size - 1) // size


@dataclass(frozen=True)
class Page:
    """صفحة واحدة: عناصرها وفهارسها الحقيقية وموقعها."""

    items: tuple[object, ...]
    page: int
    size: int
    total_pages: int
    start_index: int
    end_index: int
    has_previous: bool
    has_next: bool


def paginate(items: list[object], page: int, size: int) -> Page:
    """يقتطع صفحة محددة بفهارس دقيقة وأعلام تنقل صادقة."""
    if not isinstance(items, list):
        raise PaginationError("items_invalid", "العناصر قائمة")
    if not isinstance(page, int) or isinstance(page, bool) or page < 1 or page > _MAX_PAGE:
        raise PaginationError("page_invalid", "رقم الصفحة عدد صحيح من 1")
    total = len(items)
    pages = page_count(total, size)
    if page > pages:
        raise PaginationError("page_out_of_range", "الصفحة تتجاوز العدد الكلي: " + str(pages))
    start = (page - 1) * size
    end = min(start + size, total)
    return Page(
        items=tuple(items[start:end]),
        page=page,
        size=size,
        total_pages=pages,
        start_index=start,
        end_index=end,
        has_previous=page > 1,
        has_next=page < pages,
    )


def page_labels(current: int, total_pages: int, frame: int = 2) -> tuple[int, ...]:
    """أرقام صفحات معقولة حول الحالية (إطار متماثل مقصوص بالحدود)."""
    if not isinstance(current, int) or isinstance(current, bool) or current < 1:
        raise PaginationError("page_invalid", "الصفحة الحالية عدد صحيح من 1")
    if not isinstance(total_pages, int) or isinstance(total_pages, bool) or total_pages < 0:
        raise PaginationError("total_invalid", "إجمالي الصفحات عدد صحيح غير سالب")
    if not isinstance(frame, int) or isinstance(frame, bool) or frame < 0 or frame > 10:
        raise PaginationError("frame_invalid", "الإطار عدد صحيح بين 0 و 10")
    if current > total_pages:
        raise PaginationError("page_out_of_range", "الصفحة الحالية تتجاوز الإجمالي")
    low = max(1, current - frame)
    high = min(total_pages, current + frame)
    return tuple(range(low, high + 1))


__all__ = [
    "PaginationError",
    "Page",
    "page_count",
    "paginate",
    "page_labels",
]
