# -*- coding: utf-8 -*-
"""veio_update_size_label — تسمية حجم التحديث لنظام Veio.

تُظهر شاشة التحديث حجم الحزمة المطلوب تنزيله بقياس مختصر مقروء،
مثل "1.5 MB" أو "2.33 GB"، بدلًا من رقم بايتات خام.

العقد:
1. format_update_size(size_bytes) تستقبل عددًا صحيحًا غير سالب وتعيد سلسلة قياس.
2. أقل من 1024 بايت: رقم صحيح ثم " B" (مثل "512 B").
3. من 1024 حتى أقل من الميجابايت: كيلوبايت بمنزلة عشرية واحدة ثم " KB".
4. من الميجابايت حتى أقل من الجيجابايت: ميجابايت بمنزلة عشرية واحدة ثم " MB".
5. الجيجابايت فما فوق: جيجابايت بمنزلتين عشريتين ثم " GB".
6. الأصفار العشرية الزائدة والنقطة تُحذف (1024 تعطي "1 KB" لا "1.0 KB").
7. بسبب التقريب قد تظهر "1024 KB" أو "1024 MB" عند آخر قيمة قبل انتقال القياس.
8. bool يُرفض رغم كونه int في بايثون؛ السالب يُرفض؛ غير الصحيح يُرفض؛
   كلها برسالة عربية عبر UpdateSizeLabelError (فئة فرعية من ValueError).
9. الدالة نقية: لا تقرأ ولا تعدّل أي حالة خارجية ولا تطبع.
"""

from __future__ import annotations

__all__ = ["UpdateSizeLabelError", "format_update_size"]

_UNIT = 1024


class UpdateSizeLabelError(ValueError):
    """خطأ في مدخلات تسمية حجم التحديث."""


def _fmt(value, decimals):
    """تنسيق رقم بمنازل محددة مع حذف الأصفار والنقطة الزائدة."""
    s = "{0:.{1}f}".format(value, decimals)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def format_update_size(size_bytes):
    """تحويل حجم بالبايتات إلى تسمية قياس مختصرة."""
    if isinstance(size_bytes, bool) or not isinstance(size_bytes, int):
        raise UpdateSizeLabelError("حجم التحديث يجب أن يكون عددًا صحيحًا.")
    if size_bytes < 0:
        raise UpdateSizeLabelError("حجم التحديث لا يقبل قيمًا سالبة.")
    if size_bytes < _UNIT:
        return str(size_bytes) + " B"
    if size_bytes < _UNIT * _UNIT:
        return _fmt(size_bytes / _UNIT, 1) + " KB"
    if size_bytes < _UNIT ** 3:
        return _fmt(size_bytes / (_UNIT * _UNIT), 1) + " MB"
    return _fmt(size_bytes / (_UNIT ** 3), 2) + " GB"
