# -*- coding: utf-8 -*-
"""وحدة LUNA — نموذج تقسيم الصفحات (luna_pagination_model).

يحسب حدود شريحة صفحة من قائمة عناصر: صفحات تبدأ من 1، وصفحة فارغة
ممنوعة، وحد أعلى لحجم الصفحة يحمي من الطلبات الضخمة — حساب خالص
بلا مصدر بيانات.

العقد:
- الصفحة وحجمها عددان صحيحان ≥ 1، والحجم ≤ الحد الأعلى (افتراضي 200).
- صفحة خارج النطاق الكلي مرفوضة؛ والقائمة الفارغة ليس لها صفحات.
- الناتج حتمي ويضم الشريحة وعدد الصفحات الكلي وعدد العناصر.
- أي إدخال غير صحيح يرفع PaginationError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

from typing import Dict, List

__all__ = ["PaginationError", "DEFAULT_MAX_PAGE_SIZE", "total_pages", "paginate"]


class PaginationError(ValueError):
    """خطأ نموذج الصفحات — الرسائل عربية للمستخدم."""


DEFAULT_MAX_PAGE_SIZE = 200


def _require_positive(value, name: str) -> None:
    """يفرض عددًا صحيحًا موجبًا (يرفض المنطقية والسالب والصفر)."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise PaginationError("قيمة " + name + " يجب أن تكون عددًا صحيحًا")
    if value < 1:
        raise PaginationError("قيمة " + name + " يجب أن تكون 1 على الأقل، ووصلت: " + str(value))


def total_pages(items_count: int, page_size: int) -> int:
    """يحسب عدد الصفحات الكلي بتقريب لأعلى.

    العقد: قائمة فارغة تعطي 0؛ و5 عناصر بحجم 2 تعطي 3؛ وحجم أكبر من
    العدد يعطي 1.
    """
    if not isinstance(items_count, int) or isinstance(items_count, bool) or items_count < 0:
        raise PaginationError("عدد العناصر يجب أن يكون عددًا صحيحًا غير سالب")
    _require_positive(page_size, "حجم الصفحة")
    if items_count == 0:
        return 0
    return (items_count + page_size - 1) // page_size


def paginate(items: List[object], page: int, page_size: int, max_page_size: int = DEFAULT_MAX_PAGE_SIZE) -> Dict[str, object]:
    """يعرض شريحة الصفحة المطلوبة مع بياناتها الكاملة.

    أمثلة:
    - 5 عناصر بحجم 2 والصفحة 3 تعطي العنصر الأخير وحده.
    - الصفحة 4 من نفس القائمة مرفوضة لأن الكل 3 صفحات.

    العقد: items دائمًا قائمة؛ وpage وpage_size ضمن النطاق الصحيح؛
    وطول الشريحة ≤ page_size.
    """
    if not isinstance(items, (list, tuple)):
        raise PaginationError("العناصر يجب أن تكون قائمة أو صفًا")
    _require_positive(page, "رقم الصفحة")
    _require_positive(page_size, "حجم الصفحة")
    _require_positive(max_page_size, "الحد الأعلى للحجم")
    if page_size > max_page_size:
        raise PaginationError("حجم الصفحة يتجاوز الحد الأعلى " + str(max_page_size))
    pages = total_pages(len(items), page_size)
    if pages == 0:
        raise PaginationError("لا توجد عناصر لتقسيمها على صفحات")
    if page > pages:
        raise PaginationError("الصفحة " + str(page) + " خارج النطاق؛ الكل " + str(pages) + " صفحات")
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "items": list(items[start:end]),
        "page": page,
        "page_size": page_size,
        "total_items": len(items),
        "total_pages": pages,
    }
