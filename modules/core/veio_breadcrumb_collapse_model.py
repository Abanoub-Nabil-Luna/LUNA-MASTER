# -*- coding: utf-8 -*-
"""وحدة VEIO — نموذج تقليص مسار التنقل (veio_breadcrumb_collapse_model).

يبني شريط تنقل (breadcrumb) من مقاطع مسار، ويقلص المقاطع الوسطى إلى
علامة حذف عندما يتجاوز عددها الحد المرئي — عرضًا ثابتًا بلا واجهة.

العقد:
- الحد المرئي عدد صحيح ≥ 3 (أول + حذف + آخر على الأقل).
- تحت الحد تعرض المقاطع كلها؛ وفوقه: أول مقطع ثم علامة الحذف ثم
  آخر (الحد - 1) مقاطع بالترتيب.
- قائمة فارغة أو مقطع غير نصي أو حد غير صحيح يرفع BreadcrumbError
  برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, List

__all__ = ["BreadcrumbError", "DEFAULT_ELLIPSIS", "build_breadcrumb", "breadcrumb_from_path"]


class BreadcrumbError(ValueError):
    """خطأ نموذج التنقل — الرسائل عربية للمستخدم."""


DEFAULT_ELLIPSIS = "…"


def build_breadcrumb(segments: List[str], max_visible: int = 4, ellipsis_label: str = DEFAULT_ELLIPSIS) -> Dict[str, object]:
    """يبني أجزاء الشريط مع التقليص عند التجاوز.

    أمثلة:
    - ستة مقاطع بحد 4 تعطي [الأول، حذف، الرابع، الخامس، السادس].
    - أربعة مقاطع بحد 4 تعطي المقاطع كلها.

    العقد: طول الأجزاء ≤ max_visible دائمًا؛ وعلامة الحذف تحدث مرة
    واحدة كحد أقصى وبمنتصف القائمة لا بطرفيها.
    """
    if not isinstance(segments, (list, tuple)):
        raise BreadcrumbError("المقاطع يجب أن تكون قائمة أو صفًا")
    for segment in segments:
        if not isinstance(segment, str):
            raise BreadcrumbError("كل مقطع يجب أن يكون نصًا، ووصل: " + type(segment).__name__)
    if not isinstance(max_visible, int) or isinstance(max_visible, bool):
        raise BreadcrumbError("الحد المرئي يجب أن يكون عددًا صحيحًا")
    if max_visible < 3:
        raise BreadcrumbError("الحد المرئي يجب أن يكون 3 على الأقل، ووصل: " + str(max_visible))
    if not isinstance(ellipsis_label, str) or not ellipsis_label:
        raise BreadcrumbError("علامة الحذف يجب أن تكون نصًا غير فارغ")
    if len(segments) == 0:
        raise BreadcrumbError("لا يمكن بناء شريط من قائمة فارغة")
    if len(segments) <= max_visible:
        return {"parts": list(segments), "collapsed": False}
    tail_count = max_visible - 1
    parts: List[str] = [segments[0], ellipsis_label] + list(segments[len(segments) - tail_count:])
    return {"parts": parts, "collapsed": True}


def breadcrumb_from_path(path: str, max_visible: int = 4, ellipsis_label: str = DEFAULT_ELLIPSIS) -> Dict[str, object]:
    """يبني الشريط من مسار بفواصل "/" مع تجاهل الفواصل الزائدة.

    العقد: المقاطع الفارغة الناتجة عن فواصل متكررة تُحذف قبل البناء.
    """
    if not isinstance(path, str):
        raise BreadcrumbError("المسار يجب أن يكون نصًا")
    segments = [part for part in path.split("/") if part != ""]
    return build_breadcrumb(segments, max_visible, ellipsis_label)
