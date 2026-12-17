# -*- coding: utf-8 -*-
"""وحدة LUNA — قصّ عنوان النافذة من المنتصف (luna_window_title_ellipsis).

يقصّ عناوين النوافذ الطويلة بوضع علامة الحذف في المنتصف حتى يظل
البداية والنهاية ظاهرتين — قاعدة عرض خالصة بلا واجهة.

العقد:
- العنوان ضمن الحد يعود كما هو دون أي علامة.
- العنوان الأطول يُقص من المنتصف: رأس وذيل متساويان قدر الإمكان
  (الأرضية للرأس) وعلامة الحذف جزء من الحد.
- الحد يجب أن يتسع لعلامة الحذف ومحرفين (رأس وذيل) على الأقل.
- فواصل الأسطر داخل العنوان تُستبدل بمسافة قبل القص.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["TitleError", "DEFAULT_ELLIPSIS", "middle_ellipsis", "title_for_display"]


class TitleError(ValueError):
    """خطأ قصّ العناوين — الرسائل عربية للمستخدم."""


DEFAULT_ELLIPSIS = "…"


def _require_text(title) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(title, str):
        raise TitleError("العنوان يجب أن يكون من نوع str، ووصل: " + type(title).__name__)


def _require_limit(max_len, ellipsis: str) -> None:
    """يفرض حدًا يتسع لعلامة الحذف ومحرفين على الأقل."""
    if not isinstance(max_len, int) or isinstance(max_len, bool):
        raise TitleError("الحد يجب أن يكون عددًا صحيحًا")
    if not isinstance(ellipsis, str) or not ellipsis:
        raise TitleError("علامة الحذف يجب أن تكون نصًا غير فارغ")
    if max_len < len(ellipsis) + 2:
        raise TitleError("الحد أصغر من علامة الحذف ومحرفين (" + str(len(ellipsis) + 2) + ")")


def middle_ellipsis(title: str, max_len: int, ellipsis: str = DEFAULT_ELLIPSIS) -> str:
    """يقص من منتصف العنوان ويضع علامة الحذف مكانه.

    أمثلة:
    - "abcdefgh" بحد 5 تعطي "ab…gh".
    - عنوان قصير يعود كما هو.

    العقد: طول الناتج ≤ الحد دائمًا؛ وطول الرأس = أرضية نصف المساحة
    المتبقية، والذيل يكمل الباقي.
    """
    _require_text(title)
    _require_limit(max_len, ellipsis)
    if len(title) <= max_len:
        return title
    keep = max_len - len(ellipsis)
    head_len = keep // 2
    tail_len = keep - head_len
    return title[:head_len] + ellipsis + title[len(title) - tail_len:]


def title_for_display(title: str, max_len: int, ellipsis: str = DEFAULT_ELLIPSIS) -> str:
    """ينظف العنوان (فواصل الأسطر مسافة) ثم يقصّه من المنتصف.

    العقد: النتيجة بلا فواصل أسطر إطلاقًا؛ وطولها ≤ الحد.
    """
    _require_text(title)
    _require_limit(max_len, ellipsis)
    cleaned = title.replace("\n", " ").replace("\r", " ")
    return middle_ellipsis(cleaned, max_len, ellipsis)
